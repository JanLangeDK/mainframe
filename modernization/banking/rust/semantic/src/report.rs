//! Report lines in the legacy layouts: COBOL edited PICTUREs with MOVE semantics, trailing blanks dropped.
use crate::money::{Money, Rate, SCALE};
use crate::text::pad;

pub const COUNT: &str = "Z,ZZZ,ZZ9";
pub const AMOUNT: &str = "-Z,ZZZ,ZZZ,ZZZ,ZZ9.99";
pub const REMAINDER: &str = "-Z,ZZZ,ZZ9.999999";

fn expand(picture: &str) -> String {
    let mut out = String::new();
    let mut chars = picture.chars().peekable();
    while let Some(c) = chars.next() {
        if chars.peek() == Some(&'(') {
            chars.next();
            let n: String = chars.by_ref().take_while(|&d| d != ')').collect();
            out.extend(std::iter::repeat_n(c, n.parse().unwrap()));
        } else {
            out.push(c);
        }
    }
    out
}

/// Format `units` (with `scale` decimals) with a PICTURE such as -Z,ZZZ,ZZ9.99, +9(11).99 or .9(5):
/// excess integer digits and decimals are dropped, not rounded.
pub fn edit_units(units: i128, scale: u32, picture: &str) -> String {
    let pic = expand(picture);
    let (sign, body) = match pic.chars().next() {
        Some(s @ ('+' | '-')) => (Some(s), &pic[1..]),
        _ => (None, pic.as_str()),
    };
    let places = body.find('.').map_or(0, |i| body.len() - i - 1) as u32;
    let slots = body.chars().filter(|c| matches!(c, 'Z' | '9')).count() as u32;
    let mut v = units.abs();
    v = if places >= scale { v * 10i128.pow(places - scale) } else { v / 10i128.pow(scale - places) };
    let digits = format!("{:0width$}", v % 10i128.pow(slots), width = slots as usize);
    let mut digits = digits.chars();
    let mut out = String::new();
    if let Some(s) = sign {
        out.push(match (units < 0, s) {
            (true, _) => '-',
            (false, '+') => '+',
            _ => ' ',
        });
    }
    let mut significant = false;
    for c in body.chars() {
        match c {
            'Z' | '9' => {
                let d = digits.next().unwrap();
                significant |= d != '0' || c == '9';
                out.push(if significant { d } else { ' ' });
            }
            ',' => out.push(if significant { ',' } else { ' ' }),
            _ => {
                significant = true;
                out.push('.');
            }
        }
    }
    out
}

pub fn edit(m: Money, picture: &str) -> String {
    edit_units(m.0, SCALE, picture)
}

pub fn edit_rate(r: Rate, picture: &str) -> String {
    edit_units(r.0, 5, picture)
}

pub fn edit_count(n: usize, picture: &str) -> String {
    edit_units(n as i128, 0, picture)
}

pub fn line(parts: &[&str]) -> String {
    parts.concat().trim_end().to_string()
}

pub fn counted(label: &str, n: usize) -> String {
    line(&[&pad(label, 20), &edit_count(n, COUNT)])
}

pub fn money(label: &str, v: Money) -> String {
    line(&[&pad(label, 20), &edit(v, AMOUNT)])
}

pub fn remainder(label: &str, v: Money) -> String {
    line(&[&pad(label, 20), &edit(v, REMAINDER)])
}

/// Number of errors, ZZ,ZZ9 after a 30-column label.
pub fn errors(label: &str, n: usize) -> String {
    line(&[&pad(label, 30), &edit_count(n, "ZZ,ZZ9")])
}

pub fn check(label: &str, ok: bool) -> String {
    line(&[&pad(label, 30), if ok { "PASS" } else { "FAIL" }])
}
