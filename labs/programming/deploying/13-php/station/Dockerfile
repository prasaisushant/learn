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
