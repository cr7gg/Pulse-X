#[path = "../runtime/pulse_x.rs"]
mod pulse_x;

#[test]
fn profile_is_fixed_but_budget_can_change_in_one_process() {
    let mode = std::env::var("PULSE_X_PROFILE").unwrap_or_else(|_| "auto".to_string());
    for (gb, auto) in [(5_u64,256_u64),(8,192),(12,64),(16,32),(24,32),(32,32),(6,256),(5,256)] {
        let target = gb << 30;
        let reserve = match mode.as_str() {
            "auto" => auto,
            "6g" if gb <= 6 => 256,
            _ => 0,
        };
        let p = pulse_x::limits(target);
        assert_eq!(p.grow, target - (reserve << 20));
        assert_eq!(p.trim, target - (reserve << 19));
    }
}
