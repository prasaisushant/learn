// The library: calculates the price of a bag of coffee.
#include <stdlib.h>
#include "weigh.h"

double weigh(const char *grams, double price_per_kg) {
    return strtol(grams, NULL, 10) / 1000.0 * price_per_kg;
}
