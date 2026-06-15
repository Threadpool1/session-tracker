<template>
  <BaseChart :option="chartOption" />
</template>
<script setup>
import { computed } from "vue";
import BaseChart from "./BaseChart.vue";

const props = defineProps({ data: Array, title: String, type: { type: String, default: "pie" } });
const chartOption = computed(() => ({
  tooltip: { trigger: "item" },
  title: props.title ? { text: props.title, left: "center", textStyle: { fontSize: 14 } } : undefined,
  series: [{
    type: "pie", radius: props.type === "ring" ? ["40%", "70%"] : "60%", center: ["50%", "55%"],
    data: (props.data || []).map(d => ({ name: d.name, value: d.value })),
    label: { show: props.type !== "ring" },
  }],
}));
</script>
