#include "prices.h"
#include <ctype.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define PLACES 100

struct prices {
    size_t count;
    char *names[PLACES];
    uint32_t cents[PLACES];
};

static atomic_int in_use;

static void *get_memory(size_t size) {
    void *memory = calloc(1, size);
    if (memory) in_use++;
    return memory;
}

static void give_back(void *memory) {
    if (!memory) return;
    in_use--;
    free(memory);
}

int prices_memory_in_use(void) { return in_use; }

struct prices *prices_open(void) { return get_memory(sizeof(struct prices)); }

void prices_close(struct prices *list) {
    for (size_t i = 0; i < list->count; i++) give_back(list->names[i]);
    give_back(list);
}

static int find(const struct prices *list, const char *name) {
    for (size_t i = 0; i < list->count; i++)
        if (strcmp(list->names[i], name) == 0) return (int)i;
    return -1;
}

int prices_add(struct prices *list, const char *name, uint32_t cents) {
    if (find(list, name) >= 0) return PRICES_DUPLICATE;
    if (list->count == PLACES) return PRICES_FULL;
    char *copy = get_memory(strlen(name) + 1);
    if (!copy) return PRICES_FULL;
    strcpy(copy, name);
    list->names[list->count] = copy;
    list->cents[list->count] = cents;
    list->count++;
    return PRICES_OK;
}

int prices_get(const struct prices *list, const char *name, uint32_t *cents) {
    int place = find(list, name);
    if (place < 0) return PRICES_NOT_FOUND;
    *cents = list->cents[place];
    return PRICES_OK;
}

size_t prices_count(const struct prices *list) { return list->count; }

const char *prices_name(const struct prices *list, size_t index) {
    static _Thread_local char text[64];
    if (index >= list->count) return NULL;
    size_t i = 0;
    for (const char *c = list->names[index]; *c && i < sizeof text - 1; c++)
        text[i++] = (unsigned char)*c < 128 ? (char)toupper(*c) : *c;
    text[i] = 0;
    return text;
}

char *prices_summary(const struct prices *list) {
    uint64_t sum = 0;
    for (size_t i = 0; i < list->count; i++) sum += list->cents[i];
    char *text = get_memory(80);
    if (text) snprintf(text, 80, "%zu drinks, together %llu cents", list->count, (unsigned long long)sum);
    return text;
}

void prices_free_text(char *text) { give_back(text); }

void prices_each(const struct prices *list, prices_visit visit, void *data) {
    for (size_t i = 0; i < list->count; i++) visit(list->names[i], list->cents[i], data);
}
