<template>
  <BaseChart :option="chartOption" />
</template>
<script setup>
import { computed } from "vue";
import BaseChart from "./BaseChart.vue";

const props = defineProps({ data: Array, title: String });
const chartOption = computed(() => ({
  tooltip: { trigger: "axis" },
  title: props.title ? { text: props.title, left: "center", textStyle: { fontSize: 14 } } : undefined,
  xAxis: { type: "category", data: (props.data || []).map(d => d.date) },
  yAxis: { type: "value" },
  series: [
    { name: "Input", type: "bar", stack: "t", data: (props.data || []).map(d => d.input || 0), color: "#3B82F6" },
    { name: "Output", type: "bar", stack: "t", data: (props.data || []).map(d => d.output || 0), color: "#10B981" },
    { name: "Cache", type: "bar", stack: "t", data: (props.data || []).map(d => d.cache || 0), color: "#F59E0B" },
  ],
  grid: { left: 40, right: 20, top: props.title ? 40 : 20, bottom: 30 },
}));
</script>
