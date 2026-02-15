<script setup>
import { ref, watch, onMounted } from 'vue'
import { useNoteStore } from '../stores/noteStore'

const props = defineProps({
  noteId: String,
  initialMetadata: Object,
  createdAt: String,
  updatedAt: String
})

const emit = defineEmits(['update'])
const noteStore = useNoteStore()
const properties = ref([])
const suggestedKeys = ref([])

onMounted(async () => {
  try {
    suggestedKeys.value = await noteStore.fetchPropertyKeys()
  } catch (e) {
    console.error('Failed to fetch keys:', e)
  }
  syncFromInitial()
})

const syncFromInitial = () => {
  if (props.initialMetadata && typeof props.initialMetadata === 'object') {
    properties.value = Object.entries(props.initialMetadata).map(([key, value]) => ({ key, value }))
  } else {
    properties.value = []
  }
}

watch(() => props.noteId, () => {
  syncFromInitial()
})

watch(() => props.initialMetadata, (newVal) => {
  // 메타데이터가 외부에서 변경되었고(예: 저장 후 서버 응답), 현재 로컬 편집 중인 데이터가 없을 때만 동기화
  if (properties.value.length === 0 && newVal && Object.keys(newVal).length > 0) {
    syncFromInitial()
  }
}, { deep: true })

const addProperty = () => {
  properties.value.push({ key: '', value: '' })
}

const removeProperty = (index) => {
  properties.value.splice(index, 1)
  emitUpdate()
}

const emitUpdate = () => {
  const metadata = {}
  properties.value.forEach(p => {
    const k = p.key ? p.key.trim() : ""
    if (k) metadata[k] = p.value
  })
  emit('update', metadata)
}

// AI 지능형 분석 로직
const isAnalyzing = ref(false)
const aiError = ref('')
const aiSuccess = ref(false)

const inferFromContent = async (content) => {
  if (!content || isAnalyzing.value) return
  
  isAnalyzing.value = true
  aiError.value = ''
  aiSuccess.value = false
  
  try {
    const data = await noteStore.analyzeContent(content)
    const aiMetadata = data.metadata || {}
    
    if (data.error) {
      aiError.value = data.error.includes('429') ? 'AI Quota exceeded. Retry in 1 min.' : data.error
      return
    }

    const currentMetadata = props.initialMetadata || {}
    
    // AI 데이터 평탄화 (객체나 배열을 문자열로 변환)
    const flattenedAiMetadata = {}
    for (const [key, value] of Object.entries(aiMetadata)) {
      if (Array.isArray(value)) {
        // 배열인 경우 (예: people 리스트)
        flattenedAiMetadata[key] = value.map(v => typeof v === 'object' ? JSON.stringify(v) : v).join(', ')
      } else if (typeof value === 'object' && value !== null) {
        // 객체인 경우
        flattenedAiMetadata[key] = JSON.stringify(value)
      } else {
        flattenedAiMetadata[key] = value
      }
    }

    const newMetadata = { ...currentMetadata, ...flattenedAiMetadata }
    
    if (Object.keys(flattenedAiMetadata).length > 0) {
      aiSuccess.value = true
      // 부모(App.vue)에게 먼저 알림 (저장 용도)
      emit('update', newMetadata)
      
      // 즉시 로컬 UI 갱신 (가장 중요)
      properties.value = Object.entries(newMetadata).map(([key, value]) => ({ key, value }))
      
      // 3초 후 성공 메시지 제거
      setTimeout(() => { aiSuccess.value = false }, 3000)
    } else {
      aiError.value = 'AI could not find new metadata.'
    }
  } catch (e) {
    aiError.value = 'Failed to connect to AI server.'
    console.error('AI Analysis failed:', e)
  } finally {
    isAnalyzing.value = false
  }
}

const formatDate = (dateStr) => {
  if (!dateStr) return '-'
  // 백엔드에서 온 시간(UTC)에 'Z'가 없으면 붙여서 UTC임을 명시
  const utcStr = dateStr.endsWith('Z') ? dateStr : dateStr + 'Z'
  const d = new Date(utcStr)
  return d.toLocaleString('ko-KR', { 
    year: 'numeric', 
    month: '2-digit', 
    day: '2-digit', 
    hour: '2-digit', 
    minute: '2-digit',
    hour12: false // 24시간 형식 선호 시
  })
}

defineExpose({ inferFromContent, isAnalyzing, aiError, aiSuccess })
</script>

<template>
  <div class="bg-black/10 rounded-lg p-3 mb-4 border border-white/5 backdrop-blur-sm">
    <div class="flex justify-between items-center mb-3">
      <h3 class="text-[9px] font-bold text-gray-500 uppercase tracking-[0.2em] flex items-center gap-2">
        ✨ Properties
      </h3>
      <button @click="addProperty" class="text-[9px] text-[var(--accent)] hover:underline font-bold uppercase tracking-widest">+ Add</button>
    </div>

    <!-- Read-only System Properties -->
    <div class="space-y-1.5 mb-3 pb-3 border-b border-white/5 opacity-60">
      <div class="flex gap-2 items-center text-[10px]">
        <span class="w-20 text-[var(--text-n)] opacity-50 italic">Created:</span>
        <span class="flex-1 text-[var(--text-n)]">{{ formatDate(createdAt) }}</span>
      </div>
      <div class="flex gap-2 items-center text-[10px]">
        <span class="w-20 text-[var(--text-n)] opacity-50 italic">Modified:</span>
        <span class="flex-1 text-[var(--text-n)]">{{ formatDate(updatedAt) }}</span>
      </div>
    </div>

    <div class="space-y-2">
      <div v-for="(prop, index) in properties" :key="index" class="flex gap-2 items-center group">
        <input v-model="prop.key" 
               @change="emitUpdate"
               placeholder="Property"
               list="suggested-keys"
               class="bg-transparent border-b border-white/10 focus:border-[var(--accent)] outline-none text-[11px] text-[var(--text-n)] opacity-60 focus:opacity-100 w-24 py-1" />
        <span class="text-gray-500">:</span>
        <input v-model="prop.value" 
               @change="emitUpdate"
               placeholder="Value"
               class="bg-transparent border-b border-white/10 focus:border-[var(--accent)] outline-none text-[11px] text-[var(--text-n)] flex-1 py-1" />
        <button @click="removeProperty(index)" class="opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-500 transition-opacity text-xs">&times;</button>
      </div>
    </div>

    <datalist id="suggested-keys">
      <option v-for="key in suggestedKeys" :key="key" :value="key" />
    </datalist>

    <div v-if="properties.length === 0" class="text-[10px] text-gray-600 italic">
      No properties defined.
    </div>
  </div>
</template>
