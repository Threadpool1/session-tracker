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
  series: [{ type: "line", data: (props.data || []).map(d => d.value || 0), smooth: true, color: "#3B82F6" }],
  grid: { left: 40, right: 20, top: props.title ? 40 : 20, bottom: 30 },
}));
</script>
