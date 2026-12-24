use heating::{Degrees, Heating, Lock, Mode, OutOfRange, Room};

#[test]
fn rooms_and_degrees_are_checked_at_the_door() {
    for good in [1, 5, 12] {
        assert!(Room::try_from(good).is_ok(), "room {good}");
    }
    for bad in [0, 13, 21, 300] {
        assert_eq!(Room::try_from(bad), Err(OutOfRange(bad)));
    }
    for good in [5, 21, 30] {
        assert!(Degrees::try_from(good).is_ok(), "{good} degrees");
    }
    for bad in [0, 4, 31, 210] {
        assert_eq!(Degrees::try_from(bad), Err(OutOfRange(bad)));
    }
}

#[test]
fn sets_a_room() -> Result<(), OutOfRange> {
    let mut heating = Heating::new().connect();
    heating.set(5.try_into()?, 21.try_into()?, Mode::Eco, Lock::Free);
    heating.set(2.try_into()?, 18.try_into()?, Mode::Comfort, Lock::Locked);
    assert_eq!(
        heating.log(),
        [
            "room 5: 21 degrees, Eco, Free",
            "room 2: 18 degrees, Comfort, Locked"
        ]
    );
    Ok(())
}

#[test]
fn the_log_can_be_read_while_offline() {
    assert!(Heating::new().log().is_empty());
}
