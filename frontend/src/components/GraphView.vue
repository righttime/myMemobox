<script setup>
import { onMounted, ref, watch, onUnmounted } from 'vue'
import * as d3 from 'd3'
import { useNoteStore } from '../stores/noteStore'

const noteStore = useNoteStore()
const svgRef = ref(null)
const containerRef = ref(null)
const showSettings = ref(false)
const isLocalMode = ref(false) // 로컬 그래프 모드 상태

let simulation = null
let resizeObserver = null

const emit = defineEmits(['selectNote'])

const getTagColor = (tags) => {
  if (!tags || tags.length === 0) return '#7C3AED'
  const firstTag = tags[0]
  let hash = 0
  for (let i = 0; i < firstTag.length; i++) {
    hash = firstTag.charCodeAt(i) + ((hash << 5) - hash)
  }
  return `hsl(${Math.abs(hash) % 360}, 70%, 60%)`
}

const toggleMode = async () => {
  isLocalMode.value = !isLocalMode.value
  await refreshGraphData()
}

const refreshGraphData = async () => {
  // 로컬 모드이면 현재 노트 ID 전달
  const targetId = isLocalMode.value ? noteStore.currentNote?.id : null
  await noteStore.fetchGraph(targetId)
  renderGraph()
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

  const svg = d3.select(svgRef.value).attr("viewBox", [0, 0, width, height]).style("cursor", "grab")
  const g = svg.append("g")
  const zoom = d3.zoom().scaleExtent([0.1, 5]).on("zoom", (event) => g.attr("transform", event.transform))
  svg.call(zoom)

  simulation = d3.forceSimulation(nodes)
    .force("link", d3.forceLink(links).id(d => d.id).distance(noteStore.graphConfig.distance))
    .force("charge", d3.forceManyBody().strength(noteStore.graphConfig.repulsion))
    .force("center", d3.forceCenter(width / 2, height / 2))
    .force("collision", d3.forceCollide().radius(25))

  const link = g.append("g")
    .attr("stroke", "#4B5563").attr("stroke-opacity", 0.4)
    .selectAll("line").data(links).join("line").attr("stroke-width", 1.5)

  const node = g.append("g")
    .selectAll("g").data(nodes).join("g").attr("cursor", "pointer")
    .on("click", (event, d) => { 
      if (d.type === 'tag') {
        const tagName = d.id.replace('tag:', '')
        // App.vue의 searchQuery에 접근하기 위해 noteStore 등을 활용하거나 이벤트를 보내야 함
        // 여기서는 selectNote 이벤트를 수정하거나 별도 이벤트를 정의
        // 일단 selectNote로 tag명을 보내고 부모에서 처리하도록 함 (문자열 체크)
        emit('selectNote', d.id)
      } else {
        if (event.ctrlKey || event.metaKey || true) emit('selectNote', d.id) 
      }
    })
    .call(drag(simulation))

    const nodeColor = (d) => {

      if (d.type === 'tag') return '#FBBF24' // Yellow for tags

      return d.id === noteStore.currentNote?.id ? '#10B981' : 'var(--accent)'

    }

  

    node.append("circle")

      .attr("r", d => d.type === 'tag' ? 4 : 6)

      .attr("fill", d => nodeColor(d))

      .attr("stroke", d => d.type === 'tag' ? '#F59E0B' : "var(--bg-p)")

      .attr("stroke-width", 1)

  

    node.append("text")

      .text(d => d.label)

      .attr("x", 10)

      .attr("y", 4)

      .attr("fill", "var(--text-n)")

      .style("font-size", "10px")

      .style("text-shadow", "0 0 3px var(--bg-p)")

      .style("user-select", "none")

  

  simulation.on("tick", () => {
    link.attr("x1", d => d.source.x).attr("y1", d => d.source.y).attr("x2", d => d.target.x).attr("y2", d => d.target.y)
    node.attr("transform", d => `translate(${d.x},${d.y})`)
  })

  function drag(sim) {
    return d3.drag()
      .on("start", (e) => { if (!e.active) sim.alphaTarget(0.3).restart(); e.subject.fx = e.subject.x; e.subject.fy = e.subject.y })
      .on("drag", (e) => { e.subject.fx = e.x; e.subject.fy = e.y })
      .on("end", (e) => { if (!e.active) sim.alphaTarget(0); e.subject.fx = null; e.subject.fy = null })
  }
}

onMounted(async () => {
  await refreshGraphData()
  resizeObserver = new ResizeObserver(() => renderGraph())
  if (containerRef.value) resizeObserver.observe(containerRef.value)
})

onUnmounted(() => { if (resizeObserver) resizeObserver.disconnect() })

// 노트가 바뀌면 로컬 모드일 경우 데이터를 다시 불러와야 함
watch(() => noteStore.currentNote?.id, async () => {
  if (isLocalMode.value) await refreshGraphData()
  else renderGraph()
})

watch(() => noteStore.graphConfig, () => {
  if (simulation) {
    simulation.force("link").distance(noteStore.graphConfig.distance)
    simulation.force("charge").strength(noteStore.graphConfig.repulsion)
    simulation.alpha(0.3).restart()
  }
}, { deep: true })

watch(() => noteStore.graphData, renderGraph, { deep: true })
</script>

<template>
  <div ref="containerRef" class="w-full h-full min-h-[200px] relative bg-[var(--bg-s)] overflow-hidden group border border-white/5">
    <svg ref="svgRef" class="w-full h-full touch-none"></svg>
    
    <!-- Mode Toggle Button -->
    <div class="absolute top-2 left-2 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
      <button @click="toggleMode" 
              :class="['px-2 py-0.5 rounded text-[9px] font-bold uppercase tracking-tighter border transition-colors', 
                       isLocalMode ? 'bg-violet-600 border-violet-400 text-white' : 'bg-gray-800 border-gray-700 text-gray-400']">
        {{ isLocalMode ? 'Local' : 'Global' }}
      </button>
    </div>

    <button @click="showSettings = !showSettings" class="absolute top-2 right-2 p-1 bg-gray-800 rounded text-gray-400 hover:text-white z-10 opacity-0 group-hover:opacity-100 transition-opacity text-[10px]">⚙️</button>

    <div v-if="showSettings" class="absolute top-10 right-2 p-3 bg-[var(--bg-s)] border border-white/10 rounded-lg w-40 z-10 text-[9px] space-y-3 shadow-2xl">
      <div>
        <label class="block text-gray-500 mb-1 font-bold uppercase tracking-tighter">Force: {{ noteStore.graphConfig.repulsion }}</label>
        <input type="range" v-model.number="noteStore.graphConfig.repulsion" min="-500" max="0" step="10" class="w-full accent-[var(--accent)]" />
      </div>
      <div>
        <label class="block text-gray-500 mb-1 font-bold uppercase tracking-tighter">Dist: {{ noteStore.graphConfig.distance }}</label>
        <input type="range" v-model.number="noteStore.graphConfig.distance" min="20" max="300" step="10" class="w-full accent-[var(--accent)]" />
      </div>
    </div>

    <div v-if="!noteStore.graphData.nodes.length" class="absolute inset-0 flex items-center justify-center text-[10px] text-gray-600 italic">No links found.</div>
  </div>
</template>
