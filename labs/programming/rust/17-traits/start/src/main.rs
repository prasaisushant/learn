trait Discount {
    // the methods come here
}

fn main() {
    // Remove the // when the types exist.
    // let bill = [420, 280, 450];
    // println!("{}", receipt(&bill, &Fixed(100)));
    // println!("{}", receipt(&bill, &Percent(10)));
    // println!("{}", receipt(&bill, &ThirdFree));
    // println!("{}", receipt(&bill[..2], &ThirdFree));
    // println!("{}", receipt(&bill, &Both(Fixed(100), Percent(10))));
    // println!(
    //     "{}",
    //     receipt(&bill, &Both(Both(Fixed(100), Percent(10)), ThirdFree))
    // );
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
