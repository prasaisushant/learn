import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Executors;
import java.util.concurrent.ThreadFactory;
import java.util.concurrent.atomic.AtomicInteger;

/** A service that has the typical troubles of a Java service, on request. */
public class Trouble {
    /** One guest that nobody ever forgets. This is the leak. */
    record GuestVisit(String name, byte[] picture) {}

    static final List<GuestVisit> visits = new ArrayList<>();
    static final Object till = new Object();
    static final Object stock = new Object();

    static void bothInOrder(Object first, Object second) throws InterruptedException {
        synchronized (first) {
            Thread.sleep(200);
            synchronized (second) {
                System.out.println("sold");
            }
        }
    }

    static void callSupplier() throws InterruptedException {
        Thread.sleep(60_000); // the supplier does not answer, and there is no timeout
    }

    static double roast() {
        double heat = 0;
        long end = System.currentTimeMillis() + 30_000;
        while (System.currentTimeMillis() < end) heat += Math.sin(heat + 1);
        return heat;
    }

    static String handle(String path) throws InterruptedException {
        switch (path) {
            case "/visit" -> {
                for (int i = 0; i < 100; i++) visits.add(new GuestVisit("guest " + i, new byte[100_000]));
                return "visits kept: " + visits.size();
            }
            case "/sell" -> bothInOrder(till, stock);
            case "/deliver" -> bothInOrder(stock, till);
            case "/supplier" -> callSupplier();
            case "/roast" -> roast();
            default -> { }
        }
        return "ok";
    }

    public static void main(String[] args) throws Exception {
        AtomicInteger n = new AtomicInteger();
        ThreadFactory names = r -> new Thread(r, "worker-" + n.incrementAndGet());
        HttpServer server = HttpServer.create(new InetSocketAddress(8080), 0);
        server.setExecutor(Executors.newFixedThreadPool(8, names));
        server.createContext("/", exchange -> {
            byte[] body;
            try {
                body = (handle(exchange.getRequestURI().getPath()) + "\n").getBytes();
            } catch (InterruptedException e) {
                body = "interrupted\n".getBytes();
            }
            exchange.sendResponseHeaders(200, body.length);
            try (var out = exchange.getResponseBody()) {
                out.write(body);
            }
        });
        server.start();
        System.out.println("trouble listening on 8080");
    }
}
