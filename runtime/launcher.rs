// SPDX-License-Identifier: GPL-3.0-or-later
//! Pulse X console launcher and local diagnostics. No network dependencies.
//! The Xbox compatibility runtime and graphical settings UI are VODKA.
use std::env;
use std::fs::{self, File};
use std::io::{self, BufRead, BufReader, Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Command, ExitCode};

type Result<T> = std::result::Result<T, String>;

fn inspect(root: &Path) -> Result<()> {
    for name in ["vodka.exe", "vodka-launcher.exe"] {
        let mut header = [0; 2];
        File::open(root.join(name)).and_then(|mut f| f.read_exact(&mut header))
            .map_err(|_| format!("Cannot read {name}. Extract the whole portable ZIP."))?;
        if &header != b"MZ" {
            return Err(format!("{name} lacks a Windows executable header."));
        }
    }
    let dir = root.join("shader-replace");
    let present = fs::read_dir(dir).map_err(|_| "Missing shader-replace directory".to_string())?
        .flatten().any(|item| {
            item.path().extension().is_some_and(|x| x == "dxil")
                && item.metadata().is_ok_and(|m| m.is_file() && m.len() > 0)
        });
    if !present { return Err("No compiled replacement shaders found.".into()); }
    Ok(())
}

fn launch(root: &Path, profile: &str, game: Option<&Path>) -> Result<()> {
    inspect(root)?;
    let mut process = if let Some(file) = game {
        let full = file.canonicalize().map_err(|_| "Cannot find the supplied title path.")?;
        if !full.is_file() { return Err("Choose a title executable, not a directory.".into()); }
        let mut child = Command::new(root.join("vodka.exe"));
        child.arg("run").arg(full).args(["--execute", "--console", "series-s"]);
        child
    } else {
        Command::new(root.join("vodka-launcher.exe"))
    };
    println!("Starting VODKA with PULSE_X_PROFILE={profile}. Close other launcher sessions first.");
    let status = process.current_dir(root).env("PULSE_X_PROFILE", profile)
        .env("LARP_HITCH_MS", "65").status().map_err(|e| format!("Start failed: {e}"))?;
    if !status.success() { return Err(format!("VODKA exited with {status}")); }
    Ok(())
}

#[derive(Default, Debug)]
struct Stats {
    samples: usize,
    peak: f64,
    over: usize,
    hitches: usize,
    markers: usize,
}

// Accept common tracing key=value and single-line JSON fields. Never export
// unparsed log text. Reject unknown data instead of assuming zero usage.
fn clean(line: &str) -> String {
    let mut out = String::new();
    let mut it = line.chars().peekable();
    while let Some(c) = it.next() {
        if c == '\x1b' && it.peek() == Some(&'[') {
            it.next();
            for t in it.by_ref() { if ('@'..='~').contains(&t) { break; } }
        } else if !matches!(c, '"' | '{' | '}') { out.push(c); }
    }
    out
}

fn field<'a>(line: &'a str, key: &str) -> Option<&'a str> {
    for (pos, _) in line.match_indices(key) {
        if pos != 0 {
            let prev = line.as_bytes()[pos-1];
            if prev.is_ascii_alphanumeric() || prev == b'_' { continue; }
        }
        let tail = line[pos+key.len()..].trim_start();
        if let Some(raw) = tail.strip_prefix('=').or_else(|| tail.strip_prefix(':')) {
            return raw.trim_start().split(|c: char| c == ',' || c.is_whitespace()).next();
        }
    }
    None
}

fn stats(reader: impl BufRead, expected: &str) -> Result<Stats> {
    let mut s = Stats::default();
    for line in reader.lines() {
        let line = clean(&line.map_err(|_| "Expected a readable UTF-8 text log.")?);
        if line.contains("Pulse X first pager sample") {
            s.markers += 1;
            if field(&line, "profile") != Some(expected) {
                return Err(format!("Expected one {expected} session. Check log order and profile."));
            }
        }
        if line.contains("hitch: frame interval") { s.hitches += 1; }
        let number = |key: &str| field(&line, key)?.parse::<f64>().ok().filter(|n| n.is_finite());
        if let (Some(used), Some(budget)) = (number("card_mb"), number("budget_mb")) {
            if used < 0.0 || budget <= 0.0 { continue; }
            s.samples += 1;
            s.peak = s.peak.max(used);
            if used > budget { s.over += 1; }
        }
    }
    if s.markers != 1 { return Err(format!("Need exactly one Pulse X {expected} profile marker.")); }
    if s.samples == 0 { return Err("No usable card memory samples in the log.".into()); }
    Ok(s)
}

fn compare(stock: &Path, auto: &Path) -> Result<()> {
    let read = |path, profile| {
        let input = File::open(path).map_err(|_| format!("Cannot open the {profile} log."))?;
        stats(BufReader::new(input), profile)
    };
    let a = read(stock, "Stock")?;
    let b = read(auto, "Auto")?;
    println!("Metric                         Stock       Adaptive");
    println!("Peak sampled usage (MiB)   {:>9.1}      {:>9.1}", a.peak, b.peak);
    println!("Memory samples             {:>9}      {:>9}", a.samples, b.samples);
    println!("Samples over budget        {:>9}      {:>9}", a.over, b.over);
    println!("Hitch messages             {:>9}      {:>9}", a.hitches, b.hitches);
    println!("Compare only completed runs of the same duration and settings. These are not FPS.");
    Ok(())
}

fn ask(prompt: &str) -> Result<String> {
    print!("{prompt}");
    io::stdout().flush().map_err(|e| e.to_string())?;
    let mut input = String::new();
    io::stdin().read_line(&mut input).map_err(|e| e.to_string())?;
    Ok(input.trim().trim_matches('"').to_owned())
}

fn run() -> Result<()> {
    let exe = env::current_exe().map_err(|e| e.to_string())?;
    let root = exe.parent().ok_or("Cannot locate the program directory.")?;
    let args: Vec<_> = env::args_os().skip(1).collect();
    println!("PULSE X   /   cr7gg   /   experimental build based on VODKA 0.7.7");
    if args.is_empty() {
        println!("1   Adaptive memory mode\n2   Original memory mode\n3   Check package files\n4   Compare two session logs\nQ   Quit");
        match ask("Choose an option: ")?.as_str() {
            "1" => launch(root, "auto", None),
            "2" => launch(root, "off", None),
            "3" => check(root),
            "4" => {
                let a = PathBuf::from(ask("Original (Stock) log path: ")?);
                let b = PathBuf::from(ask("Adaptive (Auto) log path: ")?);
                compare(&a, &b)
            }
            _ => Ok(()),
        }
    } else {
        match args[0].to_str() {
            Some("--check") if args.len() == 1 => check(root),
            Some("--compare") if args.len() == 3 => compare(Path::new(&args[1]), Path::new(&args[2])),
            Some(mode @ ("--auto" | "--stock")) if args.len() <= 2 => {
                let profile = if mode == "--auto" { "auto" } else { "off" };
                launch(root, profile, args.get(1).map(Path::new))
            }
            _ => Err("Usage: Pulse-X.exe --check | --compare STOCK_LOG AUTO_LOG | --auto [TITLE] | --stock [TITLE]".into()),
        }
    }
}

fn check(root: &Path) -> Result<()> {
    inspect(root)?;
    println!("Both executable headers and a shader are present. Game and driver compatibility remain untested.");
    Ok(())
}

fn main() -> ExitCode {
    let status = match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(message) => { eprintln!("{message}"); ExitCode::FAILURE }
    };
    if env::args_os().len() == 1 { let _ = ask("Press Enter to close."); }
    status
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn plain_text() {
        let log = b"Pulse X first pager sample profile=Auto\ncard_mb=5131 budget_mb=5100\nhitch: frame interval 80ms\n";
        let s = stats(&log[..], "Auto").unwrap();
        assert_eq!((s.samples, s.over, s.hitches), (1,1,1));
        assert_eq!(s.peak, 5131.0);
        assert!(stats(&log[..], "Stock").is_err());
    }

    #[test]
    fn json_and_whole_keys() {
        let log = br#"{"profile":"Stock","message":"Pulse X first pager sample"}
{"pool_budget_mb":100,"budget_mb":5000,"card_mb":4000.5}"#;
        let s = stats(&log[..], "Stock").unwrap();
        assert_eq!(s.over, 0);
        assert_eq!(s.peak, 4000.5);
    }

    #[test]
    fn reject_incomplete_or_mixed() {
        for log in ["card_mb=1 budget_mb=2", "Pulse X first pager sample profile=Auto",
            "Pulse X first pager sample profile=Auto\nPulse X first pager sample profile=Auto\ncard_mb=1 budget_mb=2"] {
            assert!(stats(log.as_bytes(), "Auto").is_err());
        }
    }
}
