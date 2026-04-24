// SPDX-License-Identifier: GPL-2.0
// eBPF program to trace scheduler wakeup events

#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>
#include <bpf/bpf_core_read.h>
#include "common.h"

char LICENSE[] SEC("license") = "GPL";

/* Ring buffer for sending events to userspace (shared with sched_switch) */
struct {
    __uint(type, BPF_MAP_TYPE_RINGBUF);
    __uint(max_entries, RINGBUF_SIZE);
} events SEC(".maps");

/* Hash map to track per-task statistics (shared) */
struct {
    __uint(type, BPF_MAP_TYPE_HASH);
    __type(key, __u32);
    __type(value, struct task_stats);
    __uint(max_entries, 10240);
} task_stats_map SEC(".maps");

/* Wakeup latency tracking */
struct {
    __uint(type, BPF_MAP_TYPE_HASH);
    __type(key, __u32);      /* PID */
    __type(value, __u64);    /* Wakeup timestamp */
    __uint(max_entries, 10240);
} wakeup_time_map SEC(".maps");

/* Helper to update task wakeup statistics */
static __always_inline void update_wakeup_stats(__u32 pid) {
    struct task_stats *stats, new_stats = {};
    
    stats = bpf_map_lookup_elem(&task_stats_map, &pid);
    if (stats) {
        __sync_fetch_and_add(&stats->num_wakeups, 1);
        stats->last_seen = bpf_ktime_get_ns();
    } else {
        /* Initialize new entry */
        new_stats.total_runtime = 0;
        new_stats.num_switches = 0;
        new_stats.num_wakeups = 1;
        new_stats.last_seen = bpf_ktime_get_ns();
        new_stats.avg_priority = 120; /* Default priority */
        bpf_map_update_elem(&task_stats_map, &pid, &new_stats, BPF_ANY);
    }
}

/**
 * Tracepoint for sched:sched_wakeup
 * Triggered when a task is woken up
 * 
 * Context: comm, pid, prio, target_cpu
 */
SEC("tp/sched/sched_wakeup")
int trace_sched_wakeup(struct trace_event_raw_sched_wakeup *ctx) {
    struct sched_event *event;
    __u64 timestamp = bpf_ktime_get_ns();
    __u32 pid = ctx->pid;
    
    /* Store wakeup time for latency calculation */
    bpf_map_update_elem(&wakeup_time_map, &pid, &timestamp, BPF_ANY);
    
    /* Reserve space in ring buffer */
    event = bpf_ringbuf_reserve(&events, sizeof(*event), 0);
    if (!event) {
        return 0;
    }
    
    /* Fill event structure */
    event->timestamp = timestamp;
    event->event_type = EVENT_SCHED_WAKEUP;
    event->cpu = ctx->target_cpu;
    
    /* Waking task info (stored as 'next' in our structure) */
    event->next_pid = pid;
    event->next_prio = ctx->prio;
    bpf_probe_read_kernel_str(&event->next_comm, sizeof(event->next_comm), ctx->comm);
    
    /* Previous task info not applicable for wakeup */
    event->prev_pid = 0;
    event->prev_prio = 0;
    event->prev_state = 0;
    event->prev_runtime = 0;
    __builtin_memset(event->prev_comm, 0, sizeof(event->prev_comm));
    
    event->flags = 0;
    
    /* Update wakeup statistics */
    update_wakeup_stats(pid);
    
    /* Submit event to userspace */
    bpf_ringbuf_submit(event, 0);
    
    return 0;
}

/**
 * Tracepoint for sched:sched_wakeup_new
 * Triggered when a new task is woken up for the first time
 */
SEC("tp/sched/sched_wakeup_new")
int trace_sched_wakeup_new(struct trace_event_raw_sched_wakeup *ctx) {
    struct sched_event *event;
    __u64 timestamp = bpf_ktime_get_ns();
    __u32 pid = ctx->pid;
    
    /* Store wakeup time */
    bpf_map_update_elem(&wakeup_time_map, &pid, &timestamp, BPF_ANY);
    
    event = bpf_ringbuf_reserve(&events, sizeof(*event), 0);
    if (!event) {
        return 0;
    }
    
    event->timestamp = timestamp;
    event->event_type = EVENT_SCHED_WAKEUP;
    event->cpu = ctx->target_cpu;
    
    event->next_pid = pid;
    event->next_prio = ctx->prio;
    bpf_probe_read_kernel_str(&event->next_comm, sizeof(event->next_comm), ctx->comm);
    
    event->prev_pid = 0;
    event->prev_prio = 0;
    event->prev_state = 0;
    event->prev_runtime = 0;
    __builtin_memset(event->prev_comm, 0, sizeof(event->prev_comm));
    
    event->flags = 1; /* Flag to indicate new task */
    
    update_wakeup_stats(pid);
    
    bpf_ringbuf_submit(event, 0);
    
    return 0;
}

/**
 * Calculate wakeup latency when task actually runs
 * This would be called from sched_switch to calculate latency
 */
SEC("tp/sched/sched_switch")
int calc_wakeup_latency(struct trace_event_raw_sched_switch *ctx) {
    __u32 pid = ctx->next_pid;
    __u64 *wakeup_ts, now = bpf_ktime_get_ns();
    __u64 latency;
    
    /* Look up when this task was woken up */
    wakeup_ts = bpf_map_lookup_elem(&wakeup_time_map, &pid);
    if (wakeup_ts) {
        latency = now - *wakeup_ts;
        
        /* Latency calculated - could send separate event or log */
        /* For now, we just clean up the map entry */
        bpf_map_delete_elem(&wakeup_time_map, &pid);
    }
    
    return 0;
}

/* Tracepoint args structures */
struct trace_event_raw_sched_wakeup {
    __u64 pad;
    char comm[16];
    __u32 pid;
    __u32 prio;
    __u32 target_cpu;
};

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
