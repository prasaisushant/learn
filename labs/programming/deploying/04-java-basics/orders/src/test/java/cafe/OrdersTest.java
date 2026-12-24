package cafe;

import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class OrdersTest {
    @Test
    void coffeeIsOnTheList() {
        assertTrue(Orders.json().contains("coffee"));
    }
}
