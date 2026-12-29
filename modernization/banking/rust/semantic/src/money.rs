//! Exact fixed-point amounts: money in micro-units (6 decimals), rates in units of 0.00001.
//! Rounding is half away from zero (R1 to 6 decimals, R2 to the cent).

pub const SCALE: u32 = 6;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord)]
pub struct Money(pub i128);

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Rate(pub i128);

/// Integer division rounded half away from zero.
fn div_half_up(n: i128, d: i128) -> i128 {
    let q = (n.abs() * 2 + d) / (2 * d);
    if n < 0 { -q } else { q }
}

impl Money {
    pub const ZERO: Money = Money(0);

    /// From an unsigned digit string with `places` implied decimals.
    pub fn from_digits(digits: &str, places: u32) -> Money {
        Money(digits.parse::<i128>().unwrap() * 10i128.pow(SCALE - places))
    }

    /// R2: rounded to the cent.
    pub fn cents(self) -> Money {
        Money(div_half_up(self.0, 10_000) * 10_000)
    }

    /// R1: one day of interest, amount x rate / 365, exact then rounded to 6 decimals.
    pub fn daily_interest(self, rate: Rate) -> Money {
        Money(div_half_up(self.0 * rate.0, 365 * 100_000))
    }

    pub fn is_zero(self) -> bool {
        self.0 == 0
    }
}

impl std::ops::Add for Money {
    type Output = Money;
    fn add(self, o: Money) -> Money {
        Money(self.0 + o.0)
    }
}

impl std::ops::Sub for Money {
    type Output = Money;
    fn sub(self, o: Money) -> Money {
        Money(self.0 - o.0)
    }
}

impl std::ops::Neg for Money {
    type Output = Money;
    fn neg(self) -> Money {
        Money(-self.0)
    }
}

impl std::ops::AddAssign for Money {
    fn add_assign(&mut self, o: Money) {
        self.0 += o.0;
    }
}

impl std::ops::SubAssign for Money {
    fn sub_assign(&mut self, o: Money) {
        self.0 -= o.0;
    }
}

impl std::iter::Sum for Money {
    fn sum<I: Iterator<Item = Money>>(iter: I) -> Money {
        iter.fold(Money::ZERO, |a, b| a + b)
    }
}
