<template>
  <div class="stat-card">
    <div class="stat-label">{{ label }}</div>
    <div class="stat-value">{{ value }}</div>
    <div v-if="change !== undefined" class="stat-change" :class="direction">{{ direction === 'up' ? '↑' : '↓' }} {{ Math.abs(change) }}{{ changeUnit }}</div>
  </div>
</template>

<script setup>
defineProps({ label: String, value: [String, Number], change: Number, direction: String, changeUnit: { type: String, default: '%' } });
</script>

<style scoped>
.stat-card { background: var(--bg-card, #fff); border-radius: 8px; padding: 20px; border: 1px solid var(--border, #E5E7EB); min-width: 200px; }
.stat-label { font-size: 13px; color: var(--text-secondary, #6B7280); margin-bottom: 8px; }
.stat-value { font-size: 28px; font-weight: 700; }
.stat-change { font-size: 12px; margin-top: 4px; }
.stat-change.up { color: #10B981; }
.stat-change.down { color: #EF4444; }
</style>
