struct Order {
    drink: String,
    cups: u32,
    hour: u32,
}

trait Rule {
    fn check(&self, order: &Order) -> bool;
    fn describe(&self) -> String;
}

struct MaxCups(u32);
struct KnownDrink(Vec<String>);
struct DrinkAfter {
    drink: String,
    hour: u32,
}
struct Not(Box<dyn Rule>);

impl Rule for MaxCups {
    fn check(&self, order: &Order) -> bool {
        order.cups <= self.0
    }
    fn describe(&self) -> String {
        format!("at most {} cups", self.0)
    }
}

impl Rule for KnownDrink {
    fn check(&self, order: &Order) -> bool {
        self.0.contains(&order.drink)
    }
    fn describe(&self) -> String {
        format!("one of {}", self.0.join(", "))
    }
}

impl Rule for DrinkAfter {
    fn check(&self, order: &Order) -> bool {
        order.drink == self.drink && order.hour >= self.hour
    }
    fn describe(&self) -> String {
        format!("{} from {} o'clock", self.drink, self.hour)
    }
}

impl Rule for Not {
    fn check(&self, order: &Order) -> bool {
        !self.0.check(order)
    }
    fn describe(&self) -> String {
        format!("not {}", self.0.describe())
    }
}

fn number(text: &str) -> Result<u32, String> {
    text.parse().map_err(|_| format!("bad number {text:?}"))
}

fn parse(line: &str) -> Result<Box<dyn Rule>, String> {
    if let Some(rest) = line.strip_prefix("not ") {
        return Ok(Box::new(Not(parse(rest)?)));
    }
    let words: Vec<&str> = line.split(' ').collect();
    match words.as_slice() {
        ["max-cups", n] => Ok(Box::new(MaxCups(number(n)?))),
        ["drinks", list] => Ok(Box::new(KnownDrink(
            list.split(',').map(|d| d.to_string()).collect(),
        ))),
        ["drink-after", drink, hour] => Ok(Box::new(DrinkAfter {
            drink: drink.to_string(),
            hour: number(hour)?,
        })),
        _ => Err(format!("unknown rule {line:?}")),
    }
}

fn main() -> Result<(), String> {
    let text = std::fs::read_to_string("rules.txt").map_err(|e| format!("rules.txt: {e}"))?;
    let rules = text.lines().map(parse).collect::<Result<Vec<_>, _>>()?;

    for (drink, cups, hour) in [
        ("latte", 3, 9),
        ("latte", 3, 12),
        ("tea", 12, 15),
        ("cola", 1, 8),
        ("mocha", 10, 23),
    ] {
        let order = Order {
            drink: drink.to_string(),
            cups,
            hour,
        };
        let answer = match rules.iter().find(|rule| !rule.check(&order)) {
            Some(rule) => format!("broken: {}", rule.describe()),
            None => String::from("ok"),
        };
        println!("{cups} {drink} at {hour}: {answer}");
    }
    if let Err(problem) = parse("max-cups many") {
        println!("{problem}");
    }
    Ok(())
}
