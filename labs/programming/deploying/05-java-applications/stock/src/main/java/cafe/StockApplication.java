package cafe;

import java.util.List;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@SpringBootApplication
@RestController
public class StockApplication {
    private final JdbcTemplate db;
    private final String branch;

    StockApplication(JdbcTemplate db, @Value("${cafe.branch}") String branch) {
        this.db = db;
        this.branch = branch;
    }

    @GetMapping("/")
    Map<String, Object> stock() {
        List<Map<String, Object>> items = db.queryForList("select name, kg from stock order by name");
        return Map.of("branch", branch, "items", items);
    }

    public static void main(String[] args) {
        SpringApplication.run(StockApplication.class, args);
    }
}
