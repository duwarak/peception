// Rust owns the replayable decision protocol; it never opens a camera or imports ML dependencies.
use serde::{Deserialize, Serialize};
use std::io::{self, BufRead, Write};

#[derive(Debug, Deserialize)]
struct Frame {
    timestamp_ms: u64,
    fresh: bool,
    person_in_zone: bool,
    motorcycle_approaching: bool,
}
#[derive(Debug, Serialize, PartialEq)]
#[serde(rename_all = "snake_case")]
enum Status {
    Alert,
    NoAlert,
    Unknown,
}

#[derive(Serialize)]
struct Decision {
    timestamp_ms: Option<u64>,
    status: Status,
    reason: &'static str,
}

fn decide(frame: Result<Frame, serde_json::Error>, last: &mut Option<u64>) -> Decision {
    let Ok(f) = frame else {
        return Decision {
            timestamp_ms: None,
            status: Status::Unknown,
            reason: "invalid_input",
        };
    };
    let previous = *last;
    if previous.is_none_or(|t| f.timestamp_ms > t) {
        *last = Some(f.timestamp_ms);
    }
    let (status, reason) = if !f.fresh {
        (Status::Unknown, "source_unavailable")
    } else if previous.is_some_and(|t| f.timestamp_ms <= t || f.timestamp_ms - t > 1500) {
        (Status::Unknown, "timestamp_gap_or_reorder")
    } else if f.person_in_zone && f.motorcycle_approaching {
        (Status::Alert, "crossing_and_approach")
    } else {
        (Status::NoAlert, "rule_not_triggered")
    };
    Decision {
        timestamp_ms: Some(f.timestamp_ms),
        status,
        reason,
    }
}

fn main() -> io::Result<()> {
    let (input, mut output) = (io::stdin().lock(), io::stdout().lock());
    let mut previous = None;
    for line in input.lines() {
        let verdict = decide(serde_json::from_str(&line?), &mut previous);
        serde_json::to_writer(&mut output, &verdict)?;
        writeln!(output)?;
        output.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn frame(t: u64, fresh: bool, p: bool, m: bool) -> Result<Frame, serde_json::Error> {
        Ok(Frame {
            timestamp_ms: t,
            fresh,
            person_in_zone: p,
            motorcycle_approaching: m,
        })
    }
    #[test]
    fn crossing_approach_alerts() {
        assert_eq!(
            decide(frame(1, true, true, true), &mut None).status,
            Status::Alert
        );
    }
    #[test]
    fn ignores_non_conflicting_movement() {
        for (p, m) in [(false, false), (false, true), (true, false)] {
            assert_eq!(
                decide(frame(1, true, p, m), &mut None).status,
                Status::NoAlert
            );
        }
    }
    #[test]
    fn loss_and_time_gaps_are_unknown() {
        let mut last = Some(100);
        for (t, fresh) in [(101, false), (101, true), (5000, true)] {
            assert_eq!(
                decide(frame(t, fresh, true, true), &mut last).status,
                Status::Unknown
            );
        }
        assert_eq!(
            decide(frame(5010, true, true, true), &mut last).status,
            Status::Alert
        );
    }
    #[test]
    fn invalid_input_is_unknown() {
        assert_eq!(
            decide(serde_json::from_str("bad"), &mut None).status,
            Status::Unknown
        );
    }
}
