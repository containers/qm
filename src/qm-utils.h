/* SPDX-License-Identifier: GPL-2.0-only
 * Copyright (C) 2026 Alexander Larsson
 * See LICENSE for the full license text.
 */

#pragma once

#include <errno.h>
#include <json-c/json.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/types.h>
#include <unistd.h>

#define N_ELEMENTS(arr) (sizeof(arr) / sizeof((arr)[0]))
#define autofree __attribute__((cleanup(cleanup_free)))
#define autoclose __attribute__((cleanup(cleanup_close)))
#define autofclose __attribute__((cleanup(cleanup_fclose)))
#define autofreejson __attribute__((cleanup(js_cleanup_json)))

static inline void cleanup_free(void *p)
{
	int saved_errno = errno;
	free(*(void **)p);
	errno = saved_errno;
}

static inline void cleanup_close(const int *fd)
{
	int saved_errno = errno;
	/* Linux releases the descriptor even when close() returns EINTR. */
	if (*fd >= 0)
		close(*fd);
	errno = saved_errno;
}

static inline void cleanup_fclose(FILE **file)
{
	int saved_errno = errno;
	if (*file)
		fclose(*file);
	errno = saved_errno;
}

static inline void *steal_ptr(void *p)
{
	void **pp = p;
	void *result = *pp;

	*pp = NULL;

	return result;
}

void oom(void) __attribute__((noreturn));
void *xmalloc(size_t size) __attribute__((malloc, alloc_size(1)));
void *xrealloc(void *ptr, size_t size) __attribute__((alloc_size(2)));
char *xstrdup(const char *string) __attribute__((malloc));
char *xasprintf(const char *format, ...) __attribute__((format(printf, 1, 2)));

#define xnew(type) ((type *)xmalloc(sizeof(type)))

typedef struct {
	const char *name;
	const char *value;
} FormatVar;

/* Expand ${name} using a name/value array terminated by {NULL}.
 * Return an allocated string; values are copied literally, without escaping or
 * recursive expansion. $$ produces a literal $. Return NULL with errno set on
 * failure (EINVAL for unknown or unterminated variables).
 * Names and values must be non-NULL strings.
 */
char *format_named(const char *format, const FormatVar vars[]);

/* Expand with the same rules directly into output. Return 0 on success or -1
 * with errno set on failure. Does not flush or close output; the caller must
 * check for buffered write errors when flushing or closing it. Invalid input
 * can leave partial output in the stream.
 */
int format_named_to(FILE *output, const char *format, const FormatVar vars[]);

/* Builds an allocated NULL-terminated vector, borrowing strings.
 * Initialize to {0}. Each add requires a non-NULL string and grows the array
 * as needed. Clear frees the array, leaving the borrowed strings untouched.
 */
typedef struct {
	char **strv;
	size_t length;
	size_t capacity;
} StrvBuilder;

void strv_builder_add(StrvBuilder *builder, const char *string);
void strv_builder_clear(StrvBuilder *builder);

#define autofreestrvbuilder __attribute__((cleanup(strv_builder_clear)))

/* A growing array of pointers. Initialize to {0}. Clear optionally frees each
 * element with free_func, then frees the array and resets it to {0}.
 */
typedef struct {
	void **items;
	size_t length;
	size_t capacity;
} PtrArray;

void ptr_array_add(PtrArray *array, void *item);
void ptr_array_clear(PtrArray *array, void (*free_func)(void *));

/* NULL compares equal only to NULL. */
bool streq(const char *a, const char *b);
bool starts_with(const char *string, const char *prefix);
bool path_starts_with(const char *path, const char *prefix);
char *join_path(const char *a, const char *b);

typedef enum {
	CHAR_ALPHA = 1 << 0,
	CHAR_DIGIT = 1 << 1,
	CHAR_HEX = 1 << 2,
	CHAR_DOT = 1 << 3,
	CHAR_DASH = 1 << 4,
	CHAR_UNDERSCORE = 1 << 5,
	CHAR_ALNUM = CHAR_ALPHA | CHAR_DIGIT,
} CharClass;

/* Match any selected ASCII character class, independently of locale.
 * NUL and non-ASCII bytes never match. The string helper accepts empty strings.
 */
bool char_in_class(unsigned char character, CharClass classes);
bool string_in_class(const char *string, CharClass classes);

/* Return an allocated absolute path with repeated slashes, . and .. resolved
 * lexically, without filesystem I/O or following symlinks. Relative paths
 * return NULL with errno set to EINVAL; .. at the root stays at the root.
 */
char *canonicalize_path(const char *path);

/* Parse positive bytes with an optional binary K/M/G/T/P/E suffix (optionally
 * followed by B or iB), or "infinity" as -1. Return false for invalid input or
 * values exceeding INT64_MAX, leaving size unchanged.
 */
bool parse_size(const char *string, int64_t *size);

char *read_text_file(const char *filename);
/* Return NULL with errno set on open/read failure. */
char *try_read_text_file(const char *filename);
void write_all(int fd, const char *data, size_t length);
void ensure_private_directory(const char *name);
void write_text_file(const char *name, const char *contents);
/* Remove a directory's contents without removing the directory itself,
 * following symlinks or crossing filesystems.
 * Missing paths succeed; return 1 and report other errors on stderr.
 */
int remove_tree_contents(const char *path);
/* Preserve named entries directly inside path, including their contents.
 * preserve is a NULL-terminated array, or NULL to remove everything.
 */
int remove_tree_contents_except(const char *path, const char *const *preserve);
/* Write a slash-separated key under /proc/sys; optional ignores missing keys.
 * Return 0 on success, -1 on failure and report errors on stderr.
 */
int sysctl_write(const char *key, const char *value, bool optional);
void set_selinux_label(const char *name, const char *context);
/* Return an allocated label, or NULL when SELinux is disabled. */
char *get_selinux_label(const char *name);

typedef struct {
	bool found;
	uint32_t start;
	uint32_t count;
} IdRange;

/* Return .found=false when the file or username has no subordinate-ID range. */
IdRange read_subid(const char *directory, const char *filename, const char *username);

/* Return an allocated path for the calling process's cgroup v2 membership. */
char *get_current_cgroup(void);

bool ns_is_mounted(const char *path);

/* Return exit status (128 + signal if killed), or -1 with errno on failure.
 * These helpers do not exit, so cleanup can continue after an error. */
int wait_child(pid_t child);

/* Also report fork, exec and wait errors on stderr. */
int run_command(char *const argv[]);

void js_cleanup_json(void *p);

/* Exact JSON type checks; NULL matches none of these types. */
bool js_is_bool(json_object *value);
bool js_is_int(json_object *value);
bool js_is_string(json_object *value);
bool js_is_array(json_object *value);
bool js_is_object(json_object *value);

/* Constructors and js_load return owned references. JSON getters return borrowed
 * references; string pointers remain valid while their JSON value is alive.
 * js_object_add, js_array_add and js_array_insert consume the supplied reference.
 * String constructors, setters and append helpers copy their input strings. */
json_object *js_new_int(int64_t value);
json_object *js_new_bool(bool value);
/* Counted arrays need no terminator; values may be NULL when count is zero.
 * A strv is NULL-terminated; NULL also represents an empty vector. */
json_object *js_new_strings(const char *const values[], size_t count);
json_object *js_new_strv(const char *const values[]);
json_object *js_new_string(const char *value);
json_object *js_new_array(void);
json_object *js_new_object(void);

void js_object_add(json_object *object, const char *key, json_object *value);
/* Array helpers require a JSON array. js_array_get returns a borrowed value,
 * or NULL for a null element or an out-of-range index. Typed getters require
 * a non-null element of the requested type and report an error otherwise. */
size_t js_array_len(json_object *array);
json_object *js_array_get(json_object *array, size_t index);
const char *js_array_get_string(json_object *array, size_t index);
json_object *js_array_get_object(json_object *array, size_t index);
void js_array_add(json_object *array, json_object *value);
void js_array_add_string(json_object *array, const char *value);
/* Insert before index, which must be at most the current array length. */
void js_array_insert(json_object *array, size_t index, json_object *value);

/* Untyped lookup for presence checks or values interpreted by another parser. */
json_object *js_get(json_object *object, const char *key);
/* Typed field getters require a non-null value of the requested type.
 * The _maybe variants allow missing/null fields, returning NULL, 0 or false,
 * but still reject values of the wrong type. References are borrowed. */
json_object *js_get_object(json_object *object, const char *key);
json_object *js_get_array(json_object *object, const char *key);
int64_t js_get_int(json_object *object, const char *key);
bool js_get_bool(json_object *object, const char *key);
const char *js_get_string(json_object *object, const char *key);
json_object *js_get_object_maybe(json_object *object, const char *key);
json_object *js_get_array_maybe(json_object *object, const char *key);
int64_t js_get_int_maybe(json_object *object, const char *key);
bool js_get_bool_maybe(json_object *object, const char *key);
const char *js_get_string_maybe(json_object *object, const char *key);
void js_set_int(json_object *object, const char *key, int64_t value);
void js_set_bool(json_object *object, const char *key, bool value);
void js_set_string(json_object *object, const char *key, const char *value);
void js_set_strings(json_object *object, const char *key, const char *const values[],
		    size_t count);
void js_set_strv(json_object *object, const char *key, const char *const values[]);

json_object *js_load(const char *filename);
void js_save(json_object *object, const char *filename);
/* Publish a complete JSON file atomically; refuse an existing file unless
 * replace is true. New files are private to the current user.
 */
void js_save_atomic(json_object *object, const char *filename, bool replace);
bool js_contains(json_object *array, const char *value);
