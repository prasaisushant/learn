// The scale: ./scale GRAMS prints the price.
#include <stdio.h>
#include "weigh.h"

int main(int argc, char **argv) {
    (void)argc;                                  // forgets to count the arguments
    printf("%s g cost %.2f euros\n", argv[1], weigh(argv[1], 24.0));
    return 0;
}
