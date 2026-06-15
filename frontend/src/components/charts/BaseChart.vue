<template>
  <div ref="chartRef" style="width:100%;height:300px"></div>
</template>
<script setup>
import { ref, onMounted, watch } from "vue";
import * as echarts from "echarts";

const props = defineProps({ option: Object });
const chartRef = ref(null);
let chart = null;

onMounted(() => { chart = echarts.init(chartRef.value); if (props.option) chart.setOption(props.option); });
watch(() => props.option, (o) => { if (o && chart) chart.setOption(o, true); }, { deep: true });
</script>
