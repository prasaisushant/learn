trait Discount {
    /// What the guest pays for these items.
    fn apply(&self, cents: &[u32]) -> u32;
    fn name(&self) -> String;
}

struct Fixed(u32);
struct Percent(u32);
struct ThirdFree;
/// The better one of two discounts.
struct Both<A, B>(A, B);

fn sum(cents: &[u32]) -> u32 {
    cents.iter().sum()
}

impl Discount for Fixed {
    fn apply(&self, cents: &[u32]) -> u32 {
        sum(cents).saturating_sub(self.0)
    }

    fn name(&self) -> String {
        format!("{} off", self.0)
    }
}

impl Discount for Percent {
    fn apply(&self, cents: &[u32]) -> u32 {
        sum(cents) * (100 - self.0) / 100
    }

    fn name(&self) -> String {
        format!("{}%", self.0)
    }
}

impl Discount for ThirdFree {
    fn apply(&self, cents: &[u32]) -> u32 {
        let mut sorted = cents.to_vec();
        sorted.sort();
        sum(&sorted[cents.len() / 3..])
    }

    fn name(&self) -> String {
        String::from("third free")
    }
}

impl<A: Discount, B: Discount> Discount for Both<A, B> {
    fn apply(&self, cents: &[u32]) -> u32 {
        self.0.apply(cents).min(self.1.apply(cents))
    }

    fn name(&self) -> String {
        format!("{} or {}", self.0.name(), self.1.name())
    }
}

fn receipt(cents: &[u32], discount: &impl Discount) -> String {
    format!(
        "{} -> {} ({})",
        sum(cents),
        discount.apply(cents),
        discount.name()
    )
}

fn main() {
    let bill = [420, 280, 450];
    println!("{}", receipt(&bill, &Fixed(100)));
    println!("{}", receipt(&bill, &Percent(10)));
    println!("{}", receipt(&bill, &ThirdFree));
    println!("{}", receipt(&bill[..2], &ThirdFree));
    println!("{}", receipt(&bill, &Both(Fixed(100), Percent(10))));
    println!(
        "{}",
        receipt(&bill, &Both(Both(Fixed(100), Percent(10)), ThirdFree))
    );
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fixed_never_below_zero() {
        assert_eq!(Fixed(500).apply(&[200]), 0);
    }

    #[test]
    fn two_of_seven_are_free() {
        assert_eq!(ThirdFree.apply(&[1, 7, 2, 6, 3, 5, 4]), 25);
    }

    #[test]
    fn both_takes_the_better_one() {
        assert_eq!(Both(Fixed(10), Percent(50)).apply(&[100]), 50);
        assert_eq!(Both(Fixed(10), Percent(50)).apply(&[10]), 0);
    }
}
