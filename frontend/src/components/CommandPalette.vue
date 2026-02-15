<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useNoteStore } from '../stores/noteStore'

const props = defineProps({
  isOpen: Boolean
})

const emit = defineEmits(['close', 'execute'])
const noteStore = useNoteStore()
const query = ref('')
const selectedIndex = ref(0)
const inputRef = ref(null)

const commands = computed(() => {
  const baseCommands = [
    { id: 'new-note', label: 'Create new note', action: 'createNewNote' },
    { id: 'new-folder', label: 'Create new folder', action: 'createNewFolder' },
    { id: 'toggle-theme', label: 'Toggle theme (Light/Dark)', action: 'toggleTheme' },
    { id: 'open-graph', label: 'Open Graph View', action: 'openGraph' },
    { id: 'open-settings', label: 'Open Settings', action: 'openSettings' }
  ]
  
  // 노트 이동 명령 추가
  const noteCommands = noteStore.notes.map(note => ({
    id: `open-note-${note.id}`,
    label: `Open note: ${note.title}`,
    action: 'openNote',
    payload: note.id
  }))

  const all = [...baseCommands, ...noteCommands]
  
  if (!query.value) return all
  return all.filter(cmd => cmd.label.toLowerCase().includes(query.value.toLowerCase()))
})

const executeCommand = (cmd) => {
  emit('execute', cmd)
  emit('close')
  query.value = ''
  selectedIndex.value = 0
}

const handleKeydown = (e) => {
  if (!props.isOpen) return

  if (e.key === 'ArrowDown') {
    e.preventDefault()
    selectedIndex.value = (selectedIndex.value + 1) % commands.value.length
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    selectedIndex.value = (selectedIndex.value - 1 + commands.value.length) % commands.value.length
  } else if (e.key === 'Enter') {
    e.preventDefault()
    if (commands.value[selectedIndex.value]) {
      executeCommand(commands.value[selectedIndex.value])
    }
  } else if (e.key === 'Escape') {
    emit('close')
  }
}

// Focus input when opened
onMounted(() => {
  window.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown)
})
</script>

<template>
  <div v-if="isOpen" class="fixed inset-0 bg-black/50 z-50 flex justify-center items-start pt-20" @click.self="emit('close')">
    <div class="bg-gray-800 w-[600px] max-h-[500px] rounded-xl shadow-2xl border border-gray-700 flex flex-col overflow-hidden animate-in fade-in zoom-in duration-200">
      <div class="p-3 border-b border-gray-700">
        <input ref="inputRef" v-model="query" placeholder="Type a command..." 
               class="w-full bg-transparent text-lg text-white focus:outline-none px-2" autofocus />
      </div>
      <div class="flex-1 overflow-y-auto p-2">
        <div v-if="commands.length === 0" class="p-4 text-center text-gray-500 italic">
          No commands found.
        </div>
        <button v-for="(cmd, index) in commands" :key="cmd.id"
                @click="executeCommand(cmd)"
                @mouseenter="selectedIndex = index"
                :class="['w-full text-left px-4 py-3 rounded flex justify-between items-center group', 
                         index === selectedIndex ? 'bg-violet-600 text-white' : 'text-gray-300 hover:bg-gray-700']">
          <span>{{ cmd.label }}</span>
          <span v-if="index === selectedIndex" class="text-xs opacity-70">Enter to select</span>
        </button>
      </div>
    </div>
  </div>
</template>
