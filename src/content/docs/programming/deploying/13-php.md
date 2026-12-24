---
title: PHP
description: PHP-FPM and nginx, workers, php.ini, OPcache, Composer, uploads, Laravel, Symfony and WordPress, for people who operate them.
sidebar:
  order: 13
---

*Tested with PHP 8.5.14, Composer 2 and nginx 1.30 in Docker 29.10 with Compose 5.8.*

```story
The station café is the oldest one. Its web page has worked since 2009. Lena shows you how they change it: she opens a file on the server, writes a new price, saves. Done. No build, no restart.
"Try that with your Java," she says, a bit proud.
On Friday, you do it properly: containers, OPcache, everything as in the guide. On Saturday, Lena changes a price in the file. Nothing happens. She saves again. Nothing. "You have broken it," she says. Have you?
```

```guess
? A PHP program counts its visitors in a normal variable: `$count = $count + 1;`. What is `$count` for the third visitor?
- 3
+ 1, as for everybody
- It depends on the server
! PHP forgets everything after each request. Each visitor gets a program that starts from zero. This sounds wasteful, but it is the reason why PHP programs run for years: no request can leave rubbish behind for the next one.
```

## The basics first

In the other languages, a program starts once and then serves thousands of guests. PHP is different. **For each request, the program starts, does its work, and forgets everything.**

```scene
title Who does what?
b person 0,1 "Browser"
n server 33,1 "nginx" "the door"
f clock 66,1 "PHP-FPM" "the kitchen"
w1 person 100,0 "Worker 1"
w2 person 100,2 "Worker 2"
step nginx gets the request. For a picture, it answers alone. | b>n "/logo.png" blue ; n>b "file" blue | hi n
step For everything else, it asks PHP-FPM, in a language called **FastCGI**. This is **not HTTP**. | b>n "/menu" green ; n>f "FastCGI" green | hi f
step PHP-FPM gives the request to a free **worker**. The worker starts the program, answers, and wipes the table. | f>w1 "do this" green | hi w1
step Each worker can do **one** thing at a time. If all are busy, the next guest waits. | f>w2 "do this" orange | hi w2
```

- **PHP** is the language and the program that runs it.
- **PHP-FPM** (*FastCGI Process Manager*) keeps a group of PHP processes ready. This group is called a **pool**.
- **nginx** is the web server in front. PHP-FPM cannot talk to a browser.

PHP drives a very large part of all websites, most of them with **WordPress**. The large frameworks are **Laravel** and **Symfony**.

:::tip[First visit?]
Do steps 1 to 4 of the [lab](#demo-lab). Then read [workers](#how-many-workers) and [OPcache](#opcache-why-the-change-does-not-appear): most calls about PHP come from these two.
:::

## Why this matters

It is noon, and the page is slow. CPU 4 percent, memory fine, database fine. The log of PHP has one line:

`WARNING: [pool www] server reached pm.max_children setting (5), consider raising it`

Five workers are the default of the usual image. Five guests wait for a slow bank, and the whole company is offline. One number, and nobody had ever looked at it.

## Objectives

After this page you can:

- explain the way of a request through nginx and PHP-FPM
- calculate the number of workers
- write an image for production, with `php.ini`, extensions and OPcache
- explain why a change does not appear
- let large uploads through
- find the reason for 502, 504 and "File not found."
- know what is special with Laravel, Symfony and WordPress

## Prerequisites

- [Container images](/programming/deploying/02-container-images/)
- [Running it well](/programming/deploying/03-running-well/)
- [HTTP](/networking/26-http/)

## Mental model

```mermaid
flowchart LR
  B["Browser"] -->|HTTP| N["nginx<br/>static files"]
  N -->|"FastCGI, port 9000<br/>or a socket file"| M["PHP-FPM master"]
  M --> W1["worker"]
  M --> W2["worker"]
  M --> W3["worker"]
  O[("OPcache<br/>translated programs,<br/>shared by all")] --- W1
  O --- W2
  O --- W3
  W1 --> D[("Database, Redis")]
```

Everything that must survive a request is **outside** of the worker: database, Redis, files. Only the OPcache is shared, and it contains the program, not the data.

**The login is such a thing.** PHP keeps it in a **session**. By default, this is a small **file on the local disk** (`session.save_handler = files`). With one server, nobody notices. With two containers, the login is lost at random, because each one looks into its own files. Before you start a second copy, move the sessions to Redis or to the database (in Laravel: `SESSION_DRIVER=redis`). Laravel shows such a lost session also as `419 Page Expired` when somebody sends a form.

The file has a second surprise: PHP **locks** it during the whole request. If one user opens four tabs, the four requests wait for each other, and four workers are busy for one person. The developers can close the session early with `session_write_close()`.


## In depth

### Versions

| Version | Security updates until |
| --- | --- |
| 8.2 | December 31, 2026 |
| 8.3 | December 31, 2027 |
| 8.4 | December 31, 2028 |
| 8.5 | December 31, 2029 |
| 8.6 | December 31, 2030 |

(As of December 2026.) A new version comes at the end of each year. It gets four years of updates, and in the last two only for security. The jump inside of 8 is usually small. The jump from 7 to 8 often needs work, and there is a lot of PHP 7.4 still running, without updates since 2022. PHP 5 is harder: the functions `mysql_connect` and `mysql_query` were removed in 7, and no package brings them back. The code must change to PDO or `mysqli`.

### The images

| Tag | Contains | For |
| --- | --- | --- |
| `php:8.5-cli` | Only the command | Jobs, workers of a queue |
| `php:8.5-fpm` | PHP-FPM on port 9000 | Together with nginx |
| `php:8.5-apache` | The web server Apache with PHP inside | One container, simple. Many old programs need its `.htaccess` files: small files with settings of Apache in the folders of the page, for example for redirects. nginx ignores them |
| `composer:2` | The package manager | Build stage |

All of them also exist with `-alpine`. Take the normal Debian variant, unless you have tested Alpine with all your extensions: the packages have other names there, and some conversions of letters work differently.

**With Apache, only the start page works?** The rules in `.htaccess` need two things: the module (`a2enmod rewrite`) and the permission `AllowOverride All` for this folder.

In the Apache image, each connection gets a whole process with PHP inside, also for a picture. So it needs more memory for the same number of guests than nginx with PHP-FPM.

**FrankenPHP** is a newer way: web server and PHP in one program. It can also keep an application in memory between requests ("worker mode"). Then the rule "it forgets everything" is not true any more, and the program must be made for it. Two things to know before you take it:

- It contains the web server Caddy, which fetches certificates by itself as soon as it knows a domain. Behind an ingress, say `SERVER_NAME=:8080`, so that it speaks only HTTP.
- It uses threads. Extensions of a normal image do not load there. Build them again in the new image, and check that each one allows threads (*ZTS*, thread-safe).

**Extensions** are parts of PHP that are written in C, for example for MySQL. In the official images, you add them yourself:

```dockerfile
RUN docker-php-ext-install pdo_mysql
```

This compiles the extension. Some need a system library before (`apt-get install libzip-dev` for `zip`). If one is missing, the error comes only when it is used: `could not find driver`, or `Call to undefined function ...`. `php -m` lists what is there.

Extensions such as `redis` and `imagick` do not come with PHP: `pecl install redis`, then `docker-php-ext-enable redis`. One extension must **not** be in production: `xdebug`, the tool for developers. It makes PHP several times slower.

**`SQLSTATE[HY000] [2002] No such file or directory`** is not about a missing extension. With the name `localhost`, PHP looks for a MySQL on its own machine, through a socket file. In a container, there is none. Write the name of the database service.

### php.ini: the image comes without one

This is the most surprising thing about the official image: **there is no `php.ini`**. PHP then uses built-in values, and one of them is: show errors to the visitor. With names of servers, users and paths.

Two templates are in the image. Take the right one:

```dockerfile
RUN mv "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini"
COPY php.ini /usr/local/etc/php/conf.d/zz-station.ini
```

Files in `conf.d` are read after it, in alphabetical order. The last one wins, therefore the `zz`.

| Setting | Meaning | Without `php.ini` |
| --- | --- | --- |
| `display_errors` | Show errors to the visitor. In production **Off** | On |
| `memory_limit` | Largest memory **for one request** | 128M |
| `max_execution_time` | Seconds of calculation for one request. Waiting does not count | 30 |
| `upload_max_filesize` | Largest single file | 2M |
| `post_max_size` | Largest whole request, must be larger than the one before | 8M |

`php --ini` shows which files were read, `php -i` all values, `php -m` the extensions.

**A trap on normal servers:** these commands show the values of the **command line**. PHP-FPM may read other files. On Debian and Ubuntu, there are two folders, `/etc/php/8.5/cli` and `/etc/php/8.5/fpm`, and the pool file can change values too. Ask PHP-FPM itself: `php-fpm8.5 -i` (in the official image `php-fpm -i`). In our image, both read the same files.

### How many workers?

The settings of a pool are in `/usr/local/etc/php-fpm.d/www.conf`:

| Setting | Meaning |
| --- | --- |
| `pm.max_children` | Most workers at the same time. **The most important number of PHP** |
| `pm = dynamic` | Starts more workers when needed, with a reserve |
| `pm = static` | Always the full number. Best in a container |
| `pm = ondemand` | Zero workers when quiet. For many small sites on one server |
| `pm.max_requests` | A worker is replaced after so many requests. Helps against slow leaks in extensions |
| `request_terminate_timeout` | Ends a request after this time, also if it only waits |

```boxes
title 1 GB for one container
row memory
seg master and OPcache | 150 MB | orange
seg 13 workers, 60 MB each | 780 MB | blue
seg reserve | rest | green
```

**Memory for the container, minus about 150 MB, divided by the real memory of one worker.** Measure the worker with `ps` or `docker top`, as in step 3 of the lab. Typical values are 30 to 80 MB.

**Where do you write it?** You add a small file of your own to the image. PHP-FPM reads all files in `/usr/local/etc/php-fpm.d/` in alphabetical order, and the last one wins. So its name begins with `zz`. This is the one of our lab:

```ini title="pool.conf, copied to php-fpm.d/zz-station.conf"
[global]
process_control_timeout = 30s

[www]
pm = static
pm.max_children = ${FPM_CHILDREN}
pm.max_requests = 1000
pm.status_path = /fpm-status
request_terminate_timeout = 30
```

- `[global]` holds settings for PHP-FPM itself. The one here is about the stop, see [below](#in-production).
- `[www]` is the name of the pool. It must be the same as in the file of the image. Otherwise, you make a second pool. On an old server with several sites, this is what you want: one pool for each site, with its own `user` and its own `listen`. Then one broken site cannot read the files of the others.
- `${FPM_CHILDREN}` is replaced by an environment variable at the start. The **name** is our own invention. The Dockerfile sets it to 8, and you can change it for each container.

:::caution[On a normal server, the variables do not arrive]
PHP-FPM hides its environment from the workers by default (`clear_env = yes`). A variable in the systemd service is then empty in the program, although everything looks right. Pass each one on in the pool: `env[API_KEY] = $API_KEY`. The official image has `clear_env = no`, so there it works.
:::

And the other side: 13 workers can hold 13 connections to the database. With 10 containers, these are 130. Normally, PHP closes the connection after each request. With **persistent connections** (`PDO::ATTR_PERSISTENT`), each worker keeps its own, also at night. That saves time, but an open transaction of one guest can reach the next one.

Too few workers: guests wait, although the server is idle. Too many: 137, killed by the kernel.

### OPcache: why the change does not appear

PHP translates the program into its own code (*opcodes*). So that this does not happen for each guest, **OPcache** keeps the result in shared memory. Without it, PHP is several times slower. In 8.5, it is always a part of PHP.

But how does it notice a change in a file?

```scene
title Lena's change does not appear
l person 0,1 "Lena"
f file 33,1 "Menu.php" "on the disk"
o box 66,1 "OPcache" "in memory"
w clock 100,1 "Worker"
step At the first visit, PHP translates the file and puts the result into the OPcache. | f>o "Coffee" blue | hi o
step From now on, all workers read it from the memory. Nobody looks at the disk. | o>w "Coffee" green | hi w
step Lena changes the file. On the disk stands "Espresso". | l>f "Espresso" orange | hi f
step The worker still asks the OPcache. | o>w "Coffee" red | hi o
step A reload empties the OPcache. The next visit translates the new file. | f>o>w "Espresso" green | hi w
```

| Setting | What happens |
| --- | --- |
| `opcache.validate_timestamps = 1` (default) | It looks at the time of the file, at most every 2 seconds |
| `opcache.validate_timestamps = 0` | **It never looks.** Faster, and right for containers, because files do not change there |

So Lena's change was correct, and the file on the disk was new. Only the program in memory was the old one. With `0`, you need a restart or a reload (`SIGUSR2` to the master).

A second trap, without containers: if you deploy by switching a link (`current -> release-42`), nginx should send the **real** path to PHP (`$realpath_root` instead of `$document_root`). Otherwise, PHP keeps running the old release. PHP also remembers for up to 120 seconds where a link leads (`realpath_cache_ttl`), so the old release can live on for two minutes. A reload ends both.

**OPcache has a size.** Large frameworks have more than 10,000 files. If `opcache.max_accelerated_files` (10,000) or `opcache.memory_consumption` (128 MB) is too small, PHP throws translations away and makes them again, all day long. The function `opcache_get_status()` shows `cache_full: true`. Raise both. And after each start, the OPcache is empty: the first guests wait longer. Let your pipeline visit the important pages once, before the container gets guests.

### Composer

**Composer** is the package manager. `composer.json` has the wishes, `composer.lock` the exact versions. The libraries go to `vendor/`.

| Command | Where |
| --- | --- |
| `composer install` | Everywhere: installs what is in the lock file |
| `composer update` | Only at the developer: looks for new versions, changes the lock file |

For production:

```bash norun
composer install --no-dev --classmap-authoritative --no-interaction
```

| Option | Meaning |
| --- | --- |
| `--no-dev` | Without tools for tests |
| `--classmap-authoritative` | Makes a complete list of all classes. PHP does not search the disk any more |
| `--no-interaction` | Never asks a question. Important in a pipeline |

Composer checks whether the PHP version and the extensions fit. The image `composer:2` has other extensions than your final image, and then says `requires ext-gd ... is missing`. Use `--ignore-platform-req=ext-gd` for exactly this one, and test the final image with `composer check-platform-reqs`.

The developers can also write `config.platform.php` into `composer.json`, for example `8.5.0`. Then `composer update` on any laptop calculates for this version.

### One address, one script

Old pages have one file for each address: `/contact.php`. Modern programs have **one** entry, `public/index.php`, that decides everything. nginx must know it:

```nginx
root /app/public;

location / {
    try_files $uri /index.php$is_args$args;
}

location = /index.php {
    include fastcgi_params;
    fastcgi_param SCRIPT_FILENAME /app/public/index.php;
    fastcgi_pass app:9000;
}
```

| Line | Meaning |
| --- | --- |
| `root /app/public` | **Only the folder `public`** can be reached from outside. If `root` is one level too high, everybody can download `.env` with all passwords |
| `$is_args$args` | Keeps the question mark and what follows |
| `location = /index.php` | Exactly this one script. A common template, `location ~ \.php$`, starts **every** PHP file that somebody has managed to upload |
| `SCRIPT_FILENAME` | The path **in the PHP container**. If it is wrong: "File not found." |

Both containers need files: nginx the pictures and styles from `public`, PHP the program.

### The complete Dockerfile

One Dockerfile makes both images. This is the one of the lab:

```dockerfile
FROM composer:2 AS vendor
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-interaction --no-scripts --no-autoloader
COPY src ./src
RUN composer dump-autoload --no-dev --classmap-authoritative

FROM php:8.5-fpm AS app
RUN docker-php-ext-install pdo_mysql \
 && mv "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini"
COPY php.ini /usr/local/etc/php/conf.d/zz-station.ini
COPY pool.conf /usr/local/etc/php-fpm.d/zz-station.conf
ENV FPM_CHILDREN=8
WORKDIR /app
COPY --from=vendor /app/vendor ./vendor
COPY src ./src
COPY public ./public
USER www-data

FROM nginx:1.30 AS web
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY public /app/public
```

| Stage | What it does |
| --- | --- |
| `vendor` | Fetches the libraries. The two lists are copied first, for the cache. `--no-autoloader` waits with the list of classes, because our own classes are not there yet. After `COPY src`, `dump-autoload` makes it. `--no-scripts` starts no commands of the project |
| `app` | PHP-FPM with the extension, the right `php.ini`, our pool and the program. The files belong to root, and `www-data` may only read them. That is good: nobody can change the program from outside |
| `web` | nginx with its configuration and the files that everybody may see |

A build makes only the last stage by default. The option `--target` names another one, so you build twice:

```bash norun
docker build --target app -t station-app station
docker build --target web -t station-web station
```

Compose does the same with `target:`. If the program must write, for example uploads, give it a volume that belongs to `www-data`. Do not make the program itself writable.

### 502, 504, 413, and "File not found."

| You see | Meaning | Look at |
| --- | --- | --- |
| **502**, `Connection refused` | The door to PHP-FPM is closed | Does it run? Port 9000 or a socket file? |
| **502**, `upstream prematurely closed` | The worker died in the middle | Memory, `request_terminate_timeout`, a fault in an extension |
| **502**, `upstream sent too big header` | The headers of the answer, mostly cookies, are too large | `fastcgi_buffer_size` and `fastcgi_buffers` for now, smaller cookies for good |
| **504** | PHP needs longer than nginx waits (60 seconds) | `fastcgi_read_timeout`, and why it is so slow |
| `File not found.` | PHP is there, but not the script | `SCRIPT_FILENAME` |
| **413** | nginx refuses the size | `client_max_body_size`, default 1 MB |
| Upload has 0 bytes, status 200 | PHP refuses the size **without an error** | `post_max_size`, `upload_max_filesize` |
| White page, status 500 | An error that is not shown | The log |

So a large file must pass **three** gates, and the smallest one decides:

```scene
title The way of a photo
p file 0,1 "Photo" "9.5 MB"
a firewall 30,1 "nginx" "10 MB"
b firewall 65,1 "PHP: whole request" "post_max_size 9 MB"
c firewall 100,1 "PHP: one file" "upload_max_filesize 8 MB"
step The first gate is in nginx. If the file is too large here, the visitor gets an honest 413. | p>a "9.5 MB" green | hi a
step The second gate is in PHP. If the request is too large, PHP throws **everything** away, writes a warning, and goes on. The status is 200. | a>b "9.5 MB" red | hi b
step The third gate looks at each file. If one is too large, the program gets an error code 1 for it, and must tell the visitor. | b>c "" orange | hi c
```

PHP writes each upload completely into a temporary folder, normally `/tmp`, before the program starts. With a read-only file system, `/tmp` needs a writable volume, large enough for all uploads at the same time.

### Laravel, Symfony, WordPress

| | Laravel | Symfony | WordPress |
| --- | --- | --- | --- |
| How to recognise | File `artisan` | `bin/console` | `wp-config.php` |
| Settings | Variables, `.env` only locally | The same | `wp-config.php`. The official image takes variables |
| During the build or at the start | `php artisan optimize` | `composer dump-env prod`, `php bin/console cache:clear` | Nothing |
| Database changes | `php artisan migrate --force` | `php bin/console doctrine:migrations:migrate -n` | It does it itself, after a click |
| Must be able to write | `storage/`, `bootstrap/cache/` | `var/` | `wp-content/uploads/` |
| Work in the background | `php artisan queue:work`, `schedule:run` each minute | `messenger:consume` | Runs when visitors come. Better a real cron job |

(From the documentation, not tested in our lab.)

- **Laravel's pictures give 404:** `public/storage` is only a link to `storage/app/public`. `php artisan storage:link` makes it. Call it in the Dockerfile or at the start. If nginx runs in a container of its own, as on this page, it needs the same link **and** the same volume with `storage/app/public`. With several copies, a bucket is simpler.
- **`Class "...ServiceProvider" not found` only in the image:** `COPY . .` has brought the list of packages from a laptop (`bootstrap/cache/*.php`), with tools that `--no-dev` leaves out. Put `bootstrap/cache/*.php` and `vendor` into `.dockerignore`. After `composer install --no-scripts`, `php artisan package:discover` makes the list new.
- **Symfony is different:** it reads its variables at run time, so `cache:warmup` belongs into the build, with `APP_ENV=prod`.

- **`php artisan optimize` reads all variables and writes them into a file.** After that, changed variables have no effect. So call it **at the start of the container**, not in the Dockerfile. There is a second effect: Laravel then does not read the file `.env` any more. The function `env()` finds only real variables of the system, and nothing that stands only in `.env`. So it should be used only in the files of the folder `config/`.
- **`APP_DEBUG=true`** in production shows all settings on each error page, with the passwords. In Symfony, it is `APP_ENV=dev`: then the page `/_profiler` shows requests, settings and SQL to everybody.
- **`APP_KEY`** is the key for cookies. It must be the same in all copies, and must not change. You know this from [.NET](/programming/deploying/08-dotnet-production/#several-copies).
- **Workers of a queue** (`queue:work`) are programs that keep running. They know nothing of a new version until they are started again. Each one is a container of its own. On a normal server, the release script calls `php artisan queue:restart`. Each worker then finishes its job and ends, and Supervisor or systemd starts it again.
- **A job runs twice?** Laravel gives a job to a second worker if the first one has not finished after `retry_after` seconds (90 by default). So `retry_after` must be longer than the longest job, and longer than the `--timeout` of the worker. And a job should do no harm if it runs twice.
- **A job has failed for good?** It lies in the table `failed_jobs`. `php artisan queue:failed` shows the list. Repair the cause, then `php artisan queue:retry ID` (or `all`).
- **Maintenance mode only in one copy?** `php artisan down` writes a file. With `APP_MAINTENANCE_DRIVER=cache` and a common cache, it counts for all.
- **WordPress** installs updates and plugins by writing into its own folder. This does not fit to containers. Either you put plugins into the image and set `DISALLOW_FILE_MODS`, or you leave it on a server with a volume, and make good backups. Old plugins are the most frequent way in for attackers.
- **WordPress has no clock of its own.** It works off its tasks when a visitor comes. Better: `DISABLE_WP_CRON` as `true` in `wp-config.php`, and a cron job with `wp cron event run --due-now`. (`wp` is the command line tool WP-CLI.)
- **WordPress moves to another address:** it is in the database. Do not replace it with a text editor or `sed`, because many values also store their length. `wp search-replace OLD NEW` does it right.
- **A cache in front of a shop** must look at the cookies. Whoever has a basket or a login must get no stored page, and an answer with `Set-Cookie` must never be stored. But if **each** cookie counts, also those for advertising, nearly nothing comes from the cache.

## Worked example

**Problem:** "The page answers with 504, but only the export of the bookings. All others are slow too, while an export is running."

1. **504:** nginx waited 60 seconds. So the export needs longer than that.
2. **Why are the others slow?** An export blocks one worker. You look at the number of workers: 5, the default. Three people start an export, somebody clicks again because "nothing happens", and all five are busy.
3. nginx has given up, but **PHP goes on working**. A user who clicks again starts a second export while the first one is still running.
4. **Now:** `request_terminate_timeout = 70`, so that a request does not live much longer than nginx waits. And more workers, calculated from the memory.
5. **For the future:** the export goes into a queue. The page answers at once "we send you a mail".

A longer time in nginx would have made the message disappear, and the real problem larger.

## Demo lab

Files are in
[`labs/programming/deploying/13-php`](https://github.com/prasaisushant/learn/tree/main/labs/programming/deploying/13-php).

```bash norun
cd ~/learn/labs/programming/deploying/13-php
./setup.sh
```

**1. Two containers, one page.**

```bash
docker compose up -d 2> /dev/null
sleep 2
curl -s http://localhost:8140/
curl -s http://localhost:8140/menu
curl -s http://localhost:8140/robots.txt
docker compose logs --no-log-prefix app | tail -2
```

```text
Blue Cup, station, PHP 8.5.14
Coffee   3.50
Tea      2.50
User-agent: *
172.19.0.3 -  24/Dec/2026:11:35:03 +0000 "GET /index.php" 200
172.19.0.3 -  24/Dec/2026:11:35:03 +0000 "GET /index.php" 200
```

The log of PHP knows two requests, not three. nginx delivered `robots.txt` alone.

**2. Speak to PHP-FPM directly.** It listens on port 9000, but does not understand a browser. We ask from the nginx container, with at most 2 seconds of patience (`-m 2`):

```bash
docker compose exec web curl -s -m 2 http://app:9000/ ; echo "curl exit code $?"
```

```text
curl exit code 56
```

No answer that `curl` could understand. So a load balancer with an HTTP check on port 9000 will always say "sick".

**3. Count the workers.** `/slow` waits for two seconds. There are 8 workers, and 16 guests come at once:

```bash
./guests.sh 16
```

```text
      2 answered by worker 10
      2 answered by worker 11
      2 answered by worker 12
      2 answered by worker 13
      2 answered by worker 14
      2 answered by worker 7
      2 answered by worker 8
      2 answered by worker 9
finished after 4.0 seconds
```

Each worker answered twice, one guest after the other: 4 seconds instead of 2.

How large is one worker? `docker top` lists the processes of a container, and `-o` chooses the columns: the number, the real memory (`rss`, in KB) and the command:

```bash
docker top 13-php-app-1 -o pid,rss,args
```

```text
PID                 RSS                 COMMAND
13273               25804               php-fpm: master process (/usr/local/etc/php-fpm.conf)
13337               16860               php-fpm: pool www
13338               16216               php-fpm: pool www
13339               15832               php-fpm: pool www
13341               15836               php-fpm: pool www
13342               15836               php-fpm: pool www
13343               15828               php-fpm: pool www
13344               15836               php-fpm: pool www
13345               15828               php-fpm: pool www
```

The first line is the master. A worker of our tiny program needs about 16 MB after some requests, and 9 MB before the first one. A part of it, the OPcache, is counted in each line, but exists only once. So this calculation is a bit too careful, and that is good. For 1 GB: (1024 - 150) / 17 is 51 workers. A real Laravel program needs three to five times as much for each one, so measure yours after some hours of real work.

Now with only two workers. `FPM_CHILDREN` is the variable from our `pool.conf`:

```bash
FPM_CHILDREN=2 docker compose up -d 2> /dev/null
docker compose restart web 2> /dev/null
sleep 2
./guests.sh 8
docker stats --no-stream --format '{{.Name}} CPU {{.CPUPerc}} memory {{.MemUsage}}' 13-php-app-1
```

```text
      4 answered by worker 7
      4 answered by worker 8
finished after 8.0 seconds
13-php-app-1 CPU 0.01% memory 11.77MiB / 15.71GiB
```

8 seconds, and the CPU did nothing. This is the picture from "Why this matters". (We started nginx again too, because the new PHP container may have a new address, and nginx asks for it only at its start.)

**4. Lena's change.** First look at the menu, then change the file in the container, and look again:

```bash
curl -s http://localhost:8140/menu | head -1
docker compose exec -u root app sed -i 's/Coffee/Espresso/' src/Menu.php
sleep 3
docker compose exec app grep -o "'[A-Z][a-z]*' => 3.50" src/Menu.php
curl -s http://localhost:8140/menu | head -1
```

```text
Coffee   3.50
'Espresso' => 3.50
Coffee   3.50
```

The file says Espresso, the page says Coffee. Send the signal for a reload to the master, and ask again:

```bash
docker compose kill -s USR2 app 2> /dev/null
sleep 2
curl -s http://localhost:8140/menu | head -1
```

```text
Espresso 3.50
```

(In a real container, you would not change files, but build a new image.)

**5. The three gates of an upload.** nginx allows 10 MB, `post_max_size` is 9 MB, and `upload_max_filesize` is 8 MB. We send 3 MB and 9.5 MB. `-F` sends a form with a file:

```bash
curl -s -F photo=@small.jpg http://localhost:8140/photo
curl -s -w 'status %{http_code}\n' -F photo=@large.jpg http://localhost:8140/photo
```

```text
received 3000000 bytes, error code 0
received 0 bytes, error code none
status 200
```

`error code 0` means "all good". A `1` would mean that this one file is larger than `upload_max_filesize`. `none` means that there is no file at all: PHP has thrown the whole request away.

The second file has disappeared, and the status is 200. PHP writes a small warning into the log, nothing more.

**6. An error, with and without `php.ini`.** `/bookings` asks a database that does not exist. First our image:

```bash
curl -s -w 'status %{http_code}\n' http://localhost:8140/bookings
docker compose logs --no-log-prefix app | grep -m1 -o 'PDOException.*'
```

```text
status 500
PDOException: PDO::__construct(): php_network_getaddresses: getaddrinfo for db.example.internal failed: Name or service not known in /app/public/index.php:27
```

The visitor sees nothing, the log has everything. Now the same program in the untouched image. `php -S` is a small web server for tests. `-t` names its root folder, and the file at the end answers each address:

```bash
docker compose cp app:/app bare-app 2> /dev/null
docker run -d --name bare -v "$PWD/bare-app:/app:ro" php:8.5-fpm php -S 0.0.0.0:8080 -t /app/public /app/public/index.php
sleep 1
docker exec bare curl -s http://localhost:8080/bookings | head -4 | cut -c1-150
docker rm -f bare
```

```text
180efb8809e42393b8a1be54728e595bef37e749d28ca0f1f3bcb21aec2b4c99
<br />
<b>Fatal error</b>:  Uncaught PDOException: could not find driver in /app/public/index.php:27
Stack trace:
#0 /app/public/index.php(27): PDO-&gt;__construct('mysql:host=db.e...', 'station', Object(SensitiveParameterValue))
bare
```

Every visitor sees the path of the program, the beginning of the address of the database, and the name of its user. PHP hides only the password. (This image also lacks the extension for MySQL, so the error is another one.)

**7. Stop it while a guest waits.** `/slow` needs two seconds. We stop PHP after half a second:

```bash
curl -s -w 'status %{http_code}\n' http://localhost:8140/slow &
sleep 0.5
docker compose stop app 2> /dev/null
wait
docker compose start app 2> /dev/null
```

```text
answered by worker 22
status 200
```

The guest got the answer, and only then PHP ended. This is **not** the default! It works because of the line `process_control_timeout` in our `pool.conf`. We tried it without this line: status 502, in the middle of the request.

**8. Clean up** when you have done the exercises: `./teardown.sh`.

## Exercises

**Recall**

1. What does PHP keep in memory between two requests of the same visitor?
2. Which language do nginx and PHP-FPM speak with each other?
3. What is the difference between `composer install` and `composer update`?

**Apply**

4. A container has 2 GB. One worker needs 70 MB. How many workers?
5. Users must be able to upload 50 MB. Which three values do you change, and to what?
6. Which command shows whether the extension `gd` is installed?

**Troubleshoot**

7. `could not find driver` in the log. What is missing, and where do you add it?
8. nginx answers with "File not found." in one line, and status 404. Is it a missing picture?
9. After a deployment with a changed link, PHP still runs the old release. Give two reasons that are possible.

**Design**

10. A page calls a slow bank, 10 seconds for each payment, and 30 payments come at the same time. How do you protect the rest of the page?
11. A customer wants WordPress in Kubernetes with three copies. What do you have to solve?
12. Would you put nginx and PHP-FPM into one container or two? Give a reason for each.

<details>
<summary>Solutions</summary>

1. Nothing of the visitor. Only the translated program stays, in the OPcache.
2. FastCGI.
3. `install` takes the versions of the lock file. `update` searches for new ones and changes the lock file.
4. (2048 - 150) / 70 is 27. A bit less is wise, for example 25.
5. `client_max_body_size 55m`, `post_max_size = 52M`, `upload_max_filesize = 50M`. Each gate further outside is a bit larger.
6. `php -m | grep gd`
7. The extension for the database, for example `pdo_mysql`. In the Dockerfile: `docker-php-ext-install pdo_mysql`.
8. No. This text comes from PHP-FPM. The path in `SCRIPT_FILENAME` does not exist in the PHP container.
9. OPcache does not look at the files (`validate_timestamps = 0`) and nobody has reloaded PHP. Or nginx sends the path with the link, not the real one: use `$realpath_root`.
10. A queue: the page takes the order and answers at once. Or an own pool with its own limit for this address, so that it can only use up its own workers.
11. Uploads must be common for all three, for example in a bucket. Plugins belong in the image, not on the disk of one copy. Sessions and cache into Redis. The background jobs should run only once.
12. Two: each has its own limits, logs and number of copies, as Docker intends it. One: always the same version of the files on both sides, only one thing to deliver, a socket file between them. Then you need a small manager for the two processes.

</details>

## Break-fix scenario

Time limit: 20 minutes. Run `./break.sh`.

**What the user reports:** "I moved the station page to new containers. Port 8142 shows 502."

There are three faults in `broken/station`. It is finished when `/` answers with "Blue Cup", and the error of `/bookings` in the log is about the **name of the server**, not about PHP.

```bash norun
docker compose -f broken/compose.yaml up -d --build
docker compose -f broken/compose.yaml restart web
sleep 2
curl -s http://localhost:8142/
curl -s http://localhost:8142/bookings
docker compose -f broken/compose.yaml logs app | grep -o 'PDOException.*'
```

<details>
<summary>Solution</summary>

1. `docker compose -f broken/compose.yaml logs web` says `connect() failed (111: Connection refused)`. In `nginx.conf`, the port is 8080. PHP-FPM listens on 9000.
2. Now: `File not found.` The path `/var/www/html/index.php` is from another example. In our image, the script is `/app/public/index.php`.
3. `/` works. `/bookings` says `could not find driver`. In the Dockerfile, somebody has replaced the installation of the extension by `true`. Write `RUN docker-php-ext-install pdo_mysql` again. After that: `getaddrinfo for db.example.internal failed`. This is right, because this server does not exist.

</details>

## Quiz

Select or type your answers, then check them. Aim for at least 9 of 10 before you go on.

```quiz
? What happens to the variables of a PHP program after a request?
+ They are thrown away
- They stay for the next visitor
- They are written into the OPcache
! Each request begins with a clean table.

? Type the port on which PHP-FPM listens in the official image.
= 9000
! And it speaks FastCGI, not HTTP.

? Type the name of the setting with the largest number of workers.
= pm.max_children
! The default in the image is only 5.

? The page is slow, the CPU idle, and all workers are waiting for another service. What helps at once?
- More CPU
+ More workers, if there is memory
- A larger `memory_limit`
! And later, a queue or a shorter waiting time.

? A file was changed, but the page shows the old content. `validate_timestamps` is 0. What do you do?
- Delete the browser
- Wait two seconds
+ Reload PHP-FPM or start a new container
! With 0, OPcache never looks at the files again.

? An upload of 20 MB arrives with 0 bytes, and the status is 200. Who refused it?
- nginx
+ PHP
- The browser
! nginx would have answered with 413.

? Which folder should be `root` in nginx for a modern PHP program?
- The folder with `composer.json`
+ `public`
- `vendor`
! Otherwise, everybody could read `.env`.

? Which file is missing in the official PHP image, so that errors are shown to visitors? Type its name.
= php.ini
! Take `php.ini-production` as a start.

? Which command belongs in a pipeline?
+ `composer install`
- `composer update`
! `update` would change versions.

? `php artisan optimize` was called in the Dockerfile. What is the result?
- The page is faster, nothing else
+ Variables that are set at the start have no effect
- The database is changed
! It has written the values from the build into a file.
```

## Common mistakes

- **The image without a `php.ini`.**
- **`pm.max_children` on its default.**
- **`APP_DEBUG=true`** on a public page.
- **`chmod -R 777`** because "it cannot write". Give `storage/` to the user `www-data` instead.
- **An HTTP check on port 9000.** Check through nginx, or use `php-fpm-healthcheck`, a small script that speaks FastCGI.

## In production

- **The status page** (`pm.status_path`) shows free and busy workers and the length of the queue. An exporter brings it to Prometheus. An alarm on "no free worker" is the best one for PHP.
- **The slow log** (`slowlog` and `request_slowlog_timeout = 5s`) writes the line of code in which a slow request is waiting.
- **A stop is not clean by default.** The image sends SIGQUIT, "finish and go". But `process_control_timeout` is 0, so PHP-FPM waits 0 seconds for its workers, and running requests are cut off. The same happens at each reload. Set it to a little more than your longest normal request, in the section `[global]`. And give the container still more time: `docker stop -t 40`, `stop_grace_period: 40s` in Compose, or `terminationGracePeriodSeconds: 40` in Kubernetes.
- **Where are the errors?** In the official image, they go to the log of the container. If they are missing, look for these lines in the settings of PHP-FPM: `error_log = /proc/self/fd/2` and `catch_workers_output = yes`. The frameworks write into a file of their own by default. In Laravel, `LOG_CHANNEL=stderr` changes it. In Symfony, it is the setting of its library Monolog.

## The same idea in other languages

- **One worker, one request:** Gunicorn in [Python](/programming/python/) and Puma in [Ruby](/programming/deploying/14-ruby/) work with the same idea and the same calculation. [Node.js](/programming/deploying/09-nodejs-basics/) is the opposite: one worker, thousands of requests.
- **Waiting workers with an idle CPU:** you know it from [Java](/programming/deploying/06-java-troubleshooting/) and [.NET](/programming/deploying/08-dotnet-production/#stuck-threads).
- **A wrong word between two programs:** FastCGI is for PHP what WSGI and ASGI are for Python.

## Oral questions

1. *Describe the way of a request to a PHP page.* Strong answer: nginx, static or not, FastCGI, worker, forget. ([The basics first](#the-basics-first))
2. *How do you choose `pm.max_children`?* Strong answer: memory, measured worker, database connections, too few and too many. ([How many workers?](#how-many-workers))
3. *What is OPcache, and which trouble does it make?* Strong answer: translated program in memory, `validate_timestamps`, reload. ([OPcache](#opcache-why-the-change-does-not-appear))
4. *What do you change in the official image before production?* Strong answer: `php.ini`, extensions, pool, user, `vendor` from a build stage. ([php.ini](#phpini-the-image-comes-without-one))
5. *502, 504 and 413: who says it, and why?* Strong answer: all come from nginx, closed door, too slow, too large. ([502, 504, 413](#502-504-413-and-file-not-found))

## Cheat sheet

| Task | Command |
| --- | --- |
| Which settings files? | `php --ini` |
| All values | `php -i` for the command line, `php-fpm -i` for the web |
| Extensions | `php -m` |
| Test the pool | `php-fpm -tt` |
| Reload | `kill -USR2` to the master |
| Install | `composer install --no-dev --classmap-authoritative --no-interaction` |
| Known weaknesses | `composer audit` |

| Sign | First thought |
| --- | --- |
| `server reached pm.max_children` | Too few workers, or something slow behind them |
| `could not find driver` | Extension missing |
| `File not found.` | `SCRIPT_FILENAME` |
| `Allowed memory size of ... exhausted` | `memory_limit` of one request |
| Old content after a change | OPcache |
| Upload with 0 bytes | `post_max_size` |

## Primary sources

- [PHP: supported versions](https://www.php.net/supported-versions.php)
- [PHP-FPM configuration](https://www.php.net/manual/en/install.fpm.configuration.php)
- [OPcache settings](https://www.php.net/manual/en/opcache.configuration.php)
- [The official PHP image](https://hub.docker.com/_/php)
- [Composer: command line](https://getcomposer.org/doc/03-cli.md)
- [Laravel: deployment](https://laravel.com/docs/deployment)

```next
You show Lena the reload. She nods, and writes the price into the repository, not into the server. For the first time since 2009, somebody can say who changed what.
For the last of the small cafés, she has already started without you. "It is called Ruby, and it says 'convention over configuration'. I like it." Then her face changes. "It wants a master key. The man who has it is on a boat."
/programming/deploying/14-ruby/ | Ruby
```
