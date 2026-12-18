// SPDX-License-Identifier: GPL-3.0-or-later
//! Budget-aware texture pager thresholds. All values are bytes.
//! The selected adapter and reported target belong to the upstream runtime.
//! Recompute thresholds on every sample so changing budgets take effect.

use std::sync::OnceLock;

const MIB: u64 = 1 << 20;
const GIB: u64 = 1024 * MIB;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Mode {
    Auto,
    Stock,
    Legacy6,
}

fn parse(value: Option<&str>) -> Mode {
    match value {
        None | Some("auto") => Mode::Auto,
        Some("6g") => Mode::Legacy6,
        _ => Mode::Stock,
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) struct Limits {
    pub(super) grow: u64,
    pub(super) trim: u64,
}

fn policy(target: u64, mode: Mode) -> Limits {
    let stock = Limits { grow: target, trim: target };
    // Tiny test inputs, unknown budgets and sentinel values pass through.
    if !(GIB..=128 * GIB).contains(&target) {
        return stock;
    }
    let reserve = match mode {
        Mode::Stock => return stock,
        Mode::Legacy6 if target > 6 * GIB => return stock,
        Mode::Legacy6 => (target / 16).min(256 * MIB),
        Mode::Auto => {
            // Add at most 256 MiB to the upstream margin. Taper smoothly
            // from 256 MiB at 6 GiB to 32 MiB at 13 GiB and above.
            let taper = target.saturating_sub(6 * GIB).min(7 * GIB) / 32;
            (target / 16).min(256 * MIB - taper)
        }
    };
    Limits { grow: target - reserve, trim: target - reserve / 2 }
}

pub(super) fn limits(target: u64) -> Limits {
    static MODE: OnceLock<Mode> = OnceLock::new();
    let mode = *MODE.get_or_init(|| parse(std::env::var("PULSE_X_PROFILE").ok().as_deref()));
    let current = policy(target, mode);
    #[cfg(not(test))]
    if (GIB..=128 * GIB).contains(&target) {
        static FIRST: std::sync::Once = std::sync::Once::new();
        FIRST.call_once(|| {
            tracing::info!(
                profile = ?mode,
                pager_target_mib = target / MIB,
                grow_mib = current.grow / MIB,
                trim_mib = current.trim / MIB,
                "Pulse X first pager sample"
            );
        });
    }
    current
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn modes_have_a_safe_fallback() {
        assert_eq!(parse(None), Mode::Auto);
        assert_eq!(parse(Some("auto")), Mode::Auto);
        assert_eq!(parse(Some("off")), Mode::Stock);
        assert_eq!(parse(Some("6g")), Mode::Legacy6);
        assert_eq!(parse(Some("unknown")), Mode::Stock);
    }

    #[test]
    fn unknown_targets_keep_original_behavior() {
        for target in [0, 1, GIB - 1, 128 * GIB + 1, u64::MAX] {
            assert_eq!(policy(target, Mode::Auto), policy(target, Mode::Stock));
        }
    }

    #[test]
    fn reserve_tapers_and_never_underflows() {
        for (gb, reserve_mb) in [(1,64),(5,256),(6,256),(8,192),(12,64),(13,32),(24,32),(32,32),(128,32)] {
            let p = policy(gb * GIB, Mode::Auto);
            assert_eq!(p.grow, gb * GIB - reserve_mb * MIB);
            assert_eq!(p.trim, gb * GIB - reserve_mb * MIB / 2);
        }
    }

    #[test]
    fn boundaries_are_monotone_and_ordered_across_target_changes() {
        let mut last = 0;
        for m in 1024..=131072 {
            let target = m * MIB;
            let p = policy(target, Mode::Auto);
            assert!(last < p.grow && p.grow < p.trim && p.trim < target);
            assert!(target - p.grow <= 256 * MIB);
            assert!(target - p.trim <= 128 * MIB);
            last = p.grow;
        }
    }

    #[test]
    fn legacy_mode_is_unchanged() {
        assert_eq!(policy(5 * GIB, Mode::Legacy6), policy(5 * GIB, Mode::Auto));
        assert_eq!(policy(7 * GIB, Mode::Legacy6), policy(7 * GIB, Mode::Stock));
    }
}
