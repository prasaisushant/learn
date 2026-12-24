struct Monster {
    name: String,
    life: u32,
}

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
            Monster {
                name: "Milk foam".to_string(),
                life: 30,
            },
            Monster {
                name: "Coffee ground".to_string(),
                life: 50,
            },
        ],
    };

    for i in 0..game.monsters.len() {
        fight(&mut game, i);
    }

    if let Some(i) = strongest(&game.monsters) {
        let monster = &mut game.monsters[i];
        println!("a lucky punch for {}", monster.name);
        monster.life = monster.life.saturating_sub(25);
    }

    for monster in &game.monsters {
        println!("{}: {}", monster.name, monster.life);
    }
}

fn fight(game: &mut Game, i: usize) {
    let strength = game.strength();
    let monster = &mut game.monsters[i];
    monster.life = monster.life.saturating_sub(strength);
    println!("{} hits {}", game.player, monster.name);
}

/// The position of the monster with the most life.
fn strongest(monsters: &[Monster]) -> Option<usize> {
    let mut best: Option<usize> = None;
    for (i, monster) in monsters.iter().enumerate() {
        if best.is_none_or(|b| monster.life > monsters[b].life) {
            best = Some(i);
        }
    }
    best
}
