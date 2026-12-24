#[derive(Clone)]
struct Monster {
    name: String,
    life: u32,
}

#[derive(Clone)]
struct Game {
    player: String,
    level: u32,
    monsters: Vec<Monster>,
}

impl Game {
    fn strength(&self) -> u32 {
        self.level * 10
    }
}

fn main() {
    let mut game = Game {
        player: "Ada".to_string(),
        level: 2,
        monsters: vec![
            Monster { name: "Milk foam".to_string(), life: 30 },
            Monster { name: "Coffee ground".to_string(), life: 50 },
        ],
    };

    for i in 0..game.monsters.len() {
        fight(&mut game, i);
    }

    if let Some(mut monster) = strongest(&game.clone()) {
        println!("a lucky punch for {}", monster.name.clone());
        monster.life = monster.life.saturating_sub(25);
    }

    for monster in game.monsters.clone() {
        println!("{}: {}", monster.name.clone(), monster.life);
    }
}

fn fight(game: &mut Game, i: usize) {
    let mut monster = game.monsters[i].clone();
    let strength = game.clone().strength();
    monster.life = monster.life.saturating_sub(strength);
    println!("{} hits {}", game.player.clone(), monster.name);
}

fn strongest(game: &Game) -> Option<Monster> {
    let mut best: Option<Monster> = None;
    for monster in &game.monsters {
        if best.as_ref().is_none_or(|b| monster.life > b.life) {
            best = Some(monster.clone());
        }
    }
    best
}
