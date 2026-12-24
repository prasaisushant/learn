/* The program from the cellar. Do not read this before you have done the lab. */
#include <arpa/inet.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

static char listen_ip[64] = "0.0.0.0", stamps_ip[64], licence[128], lock[128], data[128] = "/data/tickets.log";
static int port = 7000;

static void read_settings(const char *file) {
  char line[256], key[64], value[128];
  FILE *f = fopen(file, "r");
  if (!f) exit(2);
  while (fgets(line, sizeof line, f)) {
    if (sscanf(line, "%63[^=]=%127s", key, value) != 2) continue;
    if (!strcmp(key, "listen")) strcpy(listen_ip, value);
    if (!strcmp(key, "stamps")) strcpy(stamps_ip, value);
    if (!strcmp(key, "licence")) strcpy(licence, value);
    if (!strcmp(key, "lock")) strcpy(lock, value);
    if (!strcmp(key, "data")) strcpy(data, value);
  }
  fclose(f);
}

static struct sockaddr_in address(const char *ip, int p) {
  struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(p)};
  inet_pton(AF_INET, ip, &a.sin_addr);
  return a;
}

static int open_port(const char *ip, int p) {
  struct sockaddr_in a = address(ip, p);
  int s = socket(AF_INET, SOCK_STREAM, 0), on = 1;
  setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
  if (bind(s, (struct sockaddr *)&a, sizeof a) || listen(s, 64)) exit(4);
  return s;
}

/* Asks the stamp server for a number. No timeout, and nobody hears about an error. */
static int stamp(void) {
  char answer[32] = {0};
  struct sockaddr_in a = address(stamps_ip, 9000);
  int s = socket(AF_INET, SOCK_STREAM, 0);
  if (s >= 0 && !connect(s, (struct sockaddr *)&a, sizeof a)) read(s, answer, sizeof answer - 1);
  if (s >= 0) close(s);
  return atoi(answer);
}

int main(int argc, char **argv) {
  signal(SIGPIPE, SIG_IGN);
  signal(SIGTERM, _exit);
  if (argc > 1 && !strcmp(argv[1], "stamps")) {
    int s = open_port("0.0.0.0", 9000);
    for (int n = 1;; n++) {
      int c = accept(s, 0, 0);
      dprintf(c, "%d\n", n);
      close(c);
    }
  }
  read_settings("/etc/theatre.conf");
  if (*licence && !fopen(licence, "r")) return 3;
  while (*lock && !access(lock, F_OK)) usleep(500000);

  int s = open_port(listen_ip, port);
  for (int ticket = 1;; ticket++) {
    char request[2048];
    int c = accept(s, 0, 0);
    if (c < 0) { usleep(100000); continue; }
    read(c, request, sizeof request);
    int number = stamp();
    FILE *f = fopen(data, "a"); /* never closed */
    if (f) {
      fprintf(f, "%ld ticket %d stamp %d\n", (long)time(0), ticket, number);
      fflush(f);
      dprintf(c, "HTTP/1.1 200 OK\r\nConnection: close\r\n\r\nticket %d\n", ticket);
    } else {
      dprintf(c, "HTTP/1.1 500 Error\r\nConnection: close\r\n\r\nerror 7\n");
    }
    close(c);
  }
}
