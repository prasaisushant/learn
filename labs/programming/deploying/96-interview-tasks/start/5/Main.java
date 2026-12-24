import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.util.concurrent.Executors;

/** Each order makes a lot of rubbish, which the garbage collector must clean up. */
public class Main {
  static volatile byte[] last;

  public static void main(String[] args) throws Exception {
    HttpServer server = HttpServer.create(new InetSocketAddress(8080), 0);
    server.setExecutor(Executors.newFixedThreadPool(8));
    server.createContext("/order", exchange -> {
      for (int i = 0; i < 64; i++) last = new byte[1024 * 1024];
      byte[] answer = "ordered\n".getBytes();
      exchange.sendResponseHeaders(200, answer.length);
      exchange.getResponseBody().write(answer);
      exchange.close();
    });
    server.createContext("/heap", exchange -> {
      byte[] answer = (Runtime.getRuntime().maxMemory() / 1024 / 1024 + "\n").getBytes();
      exchange.sendResponseHeaders(200, answer.length);
      exchange.getResponseBody().write(answer);
      exchange.close();
    });
    server.start();
    System.out.println("ready");
  }
}
