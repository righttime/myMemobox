<script setup>
import { onMounted, ref, watch, onUnmounted } from 'vue'
import * as d3 from 'd3'
import { useNoteStore } from '../stores/noteStore'

const noteStore = useNoteStore()
const svgRef = ref(null)
const containerRef = ref(null)
const showSettings = ref(false)
let simulation = null
let resizeObserver = null

const emit = defineEmits(['selectNote'])

// 태그 기반 색상 생성기
const getTagColor = (tags) => {
  if (!tags || tags.length === 0) return '#7C3AED' // 기본 보라색
  
  // 첫 번째 태그를 기반으로 색상 결정 (해시 활용)
  const firstTag = tags[0]
  let hash = 0
  for (let i = 0; i < firstTag.length; i++) {
    hash = firstTag.charCodeAt(i) + ((hash << 5) - hash)
  }
  return `hsl(${Math.abs(hash) % 360}, 70%, 60%)`
}

const renderGraph = () => {
  if (!svgRef.value || !containerRef.value || !noteStore.graphData.nodes.length) return

  const width = containerRef.value.clientWidth
  const height = containerRef.value.clientHeight

  if (simulation) simulation.stop()
  d3.select(svgRef.value).selectAll("*").remove()

  const nodes = noteStore.graphData.nodes.map(d => ({ ...d }))
  const nodeIds = new Set(nodes.map(n => n.id))
  const links = noteStore.graphData.links
    .filter(l => nodeIds.has(l.source) && nodeIds.has(l.target))
    .map(d => ({ ...d }))

  const svg = d3.select(svgRef.value)
    .attr("viewBox", [0, 0, width, height])
    .style("cursor", "grab")

  const g = svg.append("g")

  const zoom = d3.zoom()
    .scaleExtent([0.1, 5])
    .on("zoom", (event) => g.attr("transform", event.transform))

  svg.call(zoom)

  simulation = d3.forceSimulation(nodes)
    .force("link", d3.forceLink(links).id(d => d.id).distance(noteStore.graphConfig.distance))
    .force("charge", d3.forceManyBody().strength(noteStore.graphConfig.repulsion))
    .force("center", d3.forceCenter(width / 2, height / 2))
    .force("collision", d3.forceCollide().radius(20))

  const link = g.append("g")
    .attr("stroke", "#4B5563")
    .attr("stroke-opacity", 0.4)
    .selectAll("line")
    .data(links)
    .join("line")
    .attr("stroke-width", 1.5)

  const node = g.append("g")
    .selectAll("g")
    .data(nodes)
    .join("g")
    .attr("cursor", "pointer")
    .on("click", (event, d) => {
      if (event.ctrlKey || event.metaKey) emit('selectNote', d.id)
    })
    .call(drag(simulation))

  // 현재 선택된 노트는 강조색, 아니면 태그 기반 색상 적용
  const nodeColor = (d) => {
    if (d.id === noteStore.currentNote?.id) return '#10B981' // 선택 시 녹색
    return getTagColor(d.tags)
  }

  node.append("circle")
    .attr("r", 6)
    .attr("fill", d => nodeColor(d))
    .attr("stroke", "#fff")
    .attr("stroke-width", 1)

  node.append("text")
    .text(d => d.label)
    .attr("x", 10)
    .attr("y", 4)
    .attr("fill", "#E5E7EB")
    .style("font-size", "10px")
    .style("text-shadow", "0 0 3px #000")
    .style("user-select", "none")

  simulation.on("tick", () => {
    link.attr("x1", d => d.source.x).attr("y1", d => d.source.y).attr("x2", d => d.target.x).attr("y2", d => d.target.y)
    node.attr("transform", d => `translate(${d.x},${d.y})`)
  })

  function drag(sim) {
    return d3.drag()
      .on("start", (event) => {
        if (!event.active) sim.alphaTarget(0.3).restart()
        event.subject.fx = event.subject.x
        event.subject.fy = event.subject.y
      })
      .on("drag", (event) => {
        event.subject.fx = event.x
        event.subject.fy = event.y
      })
      .on("end", (event) => {
        if (!event.active) sim.alphaTarget(0)
        event.subject.fx = null
        event.subject.fy = null
      })
  }
}

onMounted(async () => {
  await noteStore.fetchGraph()
  renderGraph()
  resizeObserver = new ResizeObserver(() => renderGraph())
  if (containerRef.value) resizeObserver.observe(containerRef.value)
})

onUnmounted(() => { if (resizeObserver) resizeObserver.disconnect() })

watch(() => noteStore.graphConfig, () => {
  if (simulation) {
    simulation.force("link").distance(noteStore.graphConfig.distance)
    simulation.force("charge").strength(noteStore.graphConfig.repulsion)
    simulation.alpha(0.3).restart()
  }
}, { deep: true })

watch(() => noteStore.currentNote?.id, renderGraph)
watch(() => noteStore.graphData, renderGraph, { deep: true })
</script>

<template>
  <div ref="containerRef" class="w-full h-full min-h-[200px] relative bg-gray-900 overflow-hidden group">
    <svg ref="svgRef" class="w-full h-full touch-none"></svg>
    <button @click="showSettings = !showSettings" class="absolute top-2 right-2 p-1 bg-gray-800 rounded text-gray-400 hover:text-white z-10 opacity-0 group-hover:opacity-100 transition-opacity">⚙️</button>
    <div v-if="showSettings" class="absolute top-10 right-2 p-3 bg-gray-800/90 border border-gray-700 rounded-lg w-48 z-10 text-[10px] space-y-3 shadow-2xl">
      <div>
        <label class="block text-gray-400 mb-1 font-semibold uppercase tracking-widest">Repulsion: {{ noteStore.graphConfig.repulsion }}</label>
        <input type="range" v-model.number="noteStore.graphConfig.repulsion" min="-500" max="0" step="10" class="w-full accent-violet-600 cursor-pointer" />
      </div>
      <div>
        <label class="block text-gray-400 mb-1 font-semibold uppercase tracking-widest">Link Distance: {{ noteStore.graphConfig.distance }}</label>
        <input type="range" v-model.number="noteStore.graphConfig.distance" min="20" max="300" step="10" class="w-full accent-violet-600 cursor-pointer" />
      </div>
    </div>
    <div v-if="!noteStore.graphData.nodes.length" class="absolute inset-0 flex items-center justify-center text-xs text-gray-600 italic">No links found.</div>
    <div class="absolute bottom-2 right-2 text-[9px] text-gray-600 pointer-events-none uppercase font-bold tracking-tighter opacity-50">Wheel: Zoom • Drag: Pan • Ctrl+Click: Open</div>
  </div>
</template>
