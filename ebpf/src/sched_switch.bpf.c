// SPDX-License-Identifier: GPL-2.0
// eBPF program to trace scheduler context switches

#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>
#include <bpf/bpf_core_read.h>
#include "common.h"

char LICENSE[] SEC("license") = "GPL";

/* Ring buffer for sending events to userspace */
struct {
    __uint(type, BPF_MAP_TYPE_RINGBUF);
    __uint(max_entries, RINGBUF_SIZE);
} events SEC(".maps");

/* Hash map to track per-task statistics */
struct {
    __uint(type, BPF_MAP_TYPE_HASH);
    __type(key, __u32);      /* PID */
    __type(value, struct task_stats);
    __uint(max_entries, 10240);
} task_stats_map SEC(".maps");

/* Helper to get current timestamp */
static __always_inline __u64 get_timestamp(void) {
    return bpf_ktime_get_ns();
}

/* Helper to update task statistics */
static __always_inline void update_task_stats(__u32 pid, __u64 runtime, __u32 prio) {
    struct task_stats *stats, new_stats = {};
    
    stats = bpf_map_lookup_elem(&task_stats_map, &pid);
    if (stats) {
        __sync_fetch_and_add(&stats->total_runtime, runtime);
        __sync_fetch_and_add(&stats->num_switches, 1);
        stats->last_seen = get_timestamp();
        
        /* Update running average of priority */
        stats->avg_priority = (stats->avg_priority * 9 + prio) / 10;
    } else {
        /* First time seeing this task */
        new_stats.total_runtime = runtime;
        new_stats.num_switches = 1;
        new_stats.num_wakeups = 0;
        new_stats.last_seen = get_timestamp();
        new_stats.avg_priority = prio;
        bpf_map_update_elem(&task_stats_map, &pid, &new_stats, BPF_ANY);
    }
}

/**
 * Tracepoint for sched:sched_switch
 * Triggered when the scheduler switches from one task to another
 * 
 * Context: prev_comm, prev_pid, prev_prio, prev_state, next_comm, next_pid, next_prio
 */
SEC("tp/sched/sched_switch")
int trace_sched_switch(struct trace_event_raw_sched_switch *ctx) {
    struct sched_event *event;
    __u64 timestamp = get_timestamp();
    
    /* Reserve space in ring buffer */
    event = bpf_ringbuf_reserve(&events, sizeof(*event), 0);
    if (!event) {
        return 0;
    }
    
    /* Fill event structure */
    event->timestamp = timestamp;
    event->event_type = EVENT_SCHED_SWITCH;
    event->cpu = bpf_get_smp_processor_id();
    
    /* Previous task info */
    event->prev_pid = ctx->prev_pid;
    event->prev_prio = ctx->prev_prio;
    event->prev_state = ctx->prev_state;
    bpf_probe_read_kernel_str(&event->prev_comm, sizeof(event->prev_comm), ctx->prev_comm);
    
    /* Next task info */
    event->next_pid = ctx->next_pid;
    event->next_prio = ctx->next_prio;
    bpf_probe_read_kernel_str(&event->next_comm, sizeof(event->next_comm), ctx->next_comm);
    
    /* For runtime calculation, we'd need additional tracking */
    event->prev_runtime = 0; /* Will be calculated in userspace */
    event->flags = 0;
    
    /* Update statistics for previous task */
    update_task_stats(event->prev_pid, 0, event->prev_prio);
    
    /* Submit event to userspace */
    bpf_ringbuf_submit(event, 0);
    
    return 0;
}

/**
 * Raw tracepoint for better performance (alternative approach)
 */
SEC("raw_tp/sched_switch")
int raw_trace_sched_switch(struct bpf_raw_tracepoint_args *ctx) {
    struct task_struct *prev = (struct task_struct *)ctx->args[1];
    struct task_struct *next = (struct task_struct *)ctx->args[2];
    struct sched_event *event;
    __u64 timestamp = get_timestamp();
    
    event = bpf_ringbuf_reserve(&events, sizeof(*event), 0);
    if (!event) {
        return 0;
    }
    
    /* Fill event structure using BPF_CORE_READ */
    event->timestamp = timestamp;
    event->event_type = EVENT_SCHED_SWITCH;
    event->cpu = bpf_get_smp_processor_id();
    
    /* Read prev task info */
    event->prev_pid = BPF_CORE_READ(prev, pid);
    event->prev_prio = BPF_CORE_READ(prev, prio);
    event->prev_state = BPF_CORE_READ(prev, __state);
    bpf_probe_read_kernel_str(&event->prev_comm, sizeof(event->prev_comm), 
                              BPF_CORE_READ(prev, comm));
    
    /* Read next task info */
    event->next_pid = BPF_CORE_READ(next, pid);
    event->next_prio = BPF_CORE_READ(next, prio);
    bpf_probe_read_kernel_str(&event->next_comm, sizeof(event->next_comm), 
                              BPF_CORE_READ(next, comm));
    
    event->prev_runtime = 0;
    event->flags = 0;
    
    /* Update statistics */
    update_task_stats(event->prev_pid, 0, event->prev_prio);
    
    bpf_ringbuf_submit(event, 0);
    
    return 0;
}

/* Tracepoint args structure (kernel-specific) */
struct trace_event_raw_sched_switch {
    __u64 pad;
    char prev_comm[16];
    __u32 prev_pid;
    __u32 prev_prio;
    __u64 prev_state;
    char next_comm[16];
    __u32 next_pid;
    __u32 next_prio;
};
