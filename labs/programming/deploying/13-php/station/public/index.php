<?php

require __DIR__ . '/../vendor/autoload.php';

use BlueCup\Menu;
use Monolog\Handler\StreamHandler;
use Monolog\Logger;

$log = new Logger('station', [new StreamHandler('php://stderr')]);
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
header('Content-Type: text/plain; charset=utf-8');

switch ($path) {
    case '/':
        echo 'Blue Cup, ', getenv('BRANCH') ?: 'branch not set', ', PHP ', PHP_VERSION, "\n";
        break;
    case '/menu':
        foreach (Menu::today() as $name => $price) {
            printf("%-8s %.2f\n", $name, $price);
        }
        break;
    case '/slow':                       // waits two seconds for the bakery
        sleep(2);
        echo 'answered by worker ', getmypid(), "\n";
        break;
    case '/bookings':                   // the server of the database does not exist
        $db = new PDO('mysql:host=db.example.internal;dbname=station', 'station', 'cake-4711');
        break;
    case '/photo':
        $log->info('photo', ['bytes' => $_FILES['photo']['size'] ?? 0]);
        echo 'received ', $_FILES['photo']['size'] ?? 0, ' bytes, error code ', $_FILES['photo']['error'] ?? 'none', "\n";
        break;
    default:
        http_response_code(404);
        echo "not found\n";
}
