/* SPDX-License-Identifier: (LGPL-2.1 OR BSD-2-Clause) */
#ifndef __BPF_HELPERS_H
#define __BPF_HELPERS_H

/*
 * This header provides compatibility for BPF helper functions
 * Note: Modern libbpf includes this, but we provide it for completeness
 */

/* Helper macro to place programs, maps, license in ELF sections */
#define SEC(NAME) __attribute__((section(NAME), used))

/* Map type definitions */
#ifndef BPF_MAP_TYPE_HASH
#define BPF_MAP_TYPE_HASH 1
#endif

#ifndef BPF_MAP_TYPE_RINGBUF
#define BPF_MAP_TYPE_RINGBUF 27
#endif

/* Map update flags */
#ifndef BPF_ANY
#define BPF_ANY 0
#endif

#ifndef BPF_NOEXIST
#define BPF_NOEXIST 1
#endif

#ifndef BPF_EXIST
#define BPF_EXIST 2
#endif

/* Common BPF helper functions - these are provided by the kernel */

/*
 * bpf_map_lookup_elem
 * Look up element by key in specified map
 */
static void *(*bpf_map_lookup_elem)(void *map, const void *key) = (void *) 1;

/*
 * bpf_map_update_elem
 * Update element in specified map
 */
static int (*bpf_map_update_elem)(void *map, const void *key, const void *value,
                                   unsigned long long flags) = (void *) 2;

/*
 * bpf_map_delete_elem
 * Delete element from specified map
 */
static int (*bpf_map_delete_elem)(void *map, const void *key) = (void *) 3;

/*
 * bpf_probe_read
 * Safe read from kernel memory
 */
static int (*bpf_probe_read)(void *dst, int size, const void *src) = (void *) 4;

/*
 * bpf_ktime_get_ns
 * Get current time in nanoseconds
 */
static unsigned long long (*bpf_ktime_get_ns)(void) = (void *) 5;

/*
 * bpf_get_current_pid_tgid
 * Get current process/thread ID
 */
static unsigned long long (*bpf_get_current_pid_tgid)(void) = (void *) 14;

/*
 * bpf_get_current_comm
 * Get current task command name
 */
static int (*bpf_get_current_comm)(void *buf, int buf_size) = (void *) 16;

/*
 * bpf_get_smp_processor_id
 * Get current CPU ID
 */
static unsigned int (*bpf_get_smp_processor_id)(void) = (void *) 8;

/*
 * bpf_probe_read_kernel
 * Safe read from kernel memory (newer API)
 */
static int (*bpf_probe_read_kernel)(void *dst, __u32 size, const void *src) = (void *) 113;

/*
 * bpf_probe_read_kernel_str
 * Safe read string from kernel memory
 */
static int (*bpf_probe_read_kernel_str)(void *dst, __u32 size, const void *src) = (void *) 115;

/*
 * bpf_ringbuf_reserve
 * Reserve space in ring buffer
 */
static void *(*bpf_ringbuf_reserve)(void *ringbuf, __u64 size, __u64 flags) = (void *) 131;

/*
 * bpf_ringbuf_submit
 * Submit reserved ring buffer entry
 */
static void (*bpf_ringbuf_submit)(void *data, __u64 flags) = (void *) 132;

/*
 * bpf_ringbuf_discard
 * Discard reserved ring buffer entry
 */
static void (*bpf_ringbuf_discard)(void *data, __u64 flags) = (void *) 133;

/* Atomic operations */
#define __sync_fetch_and_add(ptr, val) __sync_fetch_and_add((unsigned long long *)(ptr), val)

/* Memory operations */
#ifndef __builtin_memset
void *__builtin_memset(void *s, int c, unsigned long n);
#endif

#ifndef __builtin_memcpy
void *__builtin_memcpy(void *dest, const void *src, unsigned long n);
#endif

#endif /* __BPF_HELPERS_H */
