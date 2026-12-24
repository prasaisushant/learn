/* The price list. R. */
#include <stddef.h>
#include <stdint.h>

struct prices;

#define PRICES_OK 0
#define PRICES_FULL (-1)
#define PRICES_DUPLICATE (-2)
#define PRICES_NOT_FOUND (-3)

/* Makes an empty list for at most 100 drinks. Close it with prices_close. NULL: no memory. */
struct prices *prices_open(void);
void prices_close(struct prices *list);

/* Adds a drink. The list copies the name. PRICES_OK, PRICES_FULL or PRICES_DUPLICATE. */
int prices_add(struct prices *list, const char *name, uint32_t cents);

/* Writes the price to *cents. PRICES_OK, or PRICES_NOT_FOUND (then *cents stays as it was). */
int prices_get(const struct prices *list, const char *name, uint32_t *cents);

size_t prices_count(const struct prices *list);

/* The name at the place `index`, in capital letters. NULL if there is none.
   The text is valid only until the next call. */
const char *prices_name(const struct prices *list, size_t index);

/* One line about the list. Free the text with prices_free_text. NULL: no memory. */
char *prices_summary(const struct prices *list);
void prices_free_text(char *text);

/* Calls `visit` for each drink. The name is valid only during the call. */
typedef void (*prices_visit)(const char *name, uint32_t cents, void *data);
void prices_each(const struct prices *list, prices_visit visit, void *data);

/* For the tests: how many pieces of memory has this library not given back yet? */
int prices_memory_in_use(void);
