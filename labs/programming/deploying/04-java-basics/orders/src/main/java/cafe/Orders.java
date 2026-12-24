package cafe;

import com.google.gson.Gson;
import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.util.List;

public class Orders {
    record Order(int id, String item, double price) {}

    static String json() {
        return new Gson().toJson(List.of(new Order(1, "coffee", 3.5), new Order(2, "cake", 4.2)));
    }

    public static void main(String[] args) throws Exception {
        int port = Integer.parseInt(System.getenv().getOrDefault("PORT", "8080"));
        HttpServer server = HttpServer.create(new InetSocketAddress(port), 0);
        server.createContext("/", exchange -> {
            int status = 200;
            byte[] body;
            try {
                body = (json() + "\n").getBytes();
            } catch (Throwable e) {
                e.printStackTrace();
                status = 500;
                body = "internal error\n".getBytes();
            }
            exchange.sendResponseHeaders(status, body.length);
            try (var out = exchange.getResponseBody()) {
                out.write(body);
            }
        });
        server.start();
        System.out.println("orders listening on " + port + ", Java " + Runtime.version().feature());
    }
}
