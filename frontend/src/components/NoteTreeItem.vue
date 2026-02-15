<script setup>
import { ref, computed } from 'vue'
import { useNoteStore } from '../stores/noteStore'

const noteStore = useNoteStore()

defineOptions({
  name: 'NoteTreeItem'
})

const props = defineProps({
  name: String,
  node: Object,
  path: { type: String, default: '' },
  level: { type: Number, default: 0 },
  currentNoteId: String
})

const emit = defineEmits(['select', 'addNote'])
const isOpen = ref(true)

const folders = computed(() => {
  if (!props.node) return []
  return Object.keys(props.node).filter(key => key !== '_notes')
})

const notes = computed(() => {
  if (!props.node) return []
  return props.node._notes || []
})

const currentPath = computed(() => {
  if (!props.name) return ''
  return props.path ? `${props.path}/${props.name}` : props.name
})

const toggleFolder = () => { isOpen.value = !isOpen.value }

const handleDeleteFolder = async () => {
  const folderObj = noteStore.folders.find(f => f.path === currentPath.value)
  if (!folderObj) return
  if (confirm(`Delete folder "${props.name}"?`)) {
    await noteStore.deleteFolder(folderObj.id)
  }
}
</script>

<template>
  <div class="tree-item" v-if="node">
    <!-- Folder Row -->
    <div v-if="name" 
         class="folder-row group flex items-center justify-between p-1 cursor-pointer hover:bg-gray-800 rounded"
         @click="toggleFolder">
      <div class="flex items-center">
        <span class="mr-1 opacity-50">{{ isOpen ? '▼' : '▶' }}</span>
        <span class="text-xs font-bold text-gray-400 uppercase tracking-widest">DIR: {{ name }}</span>
      </div>
      <div class="flex gap-1 opacity-0 group-hover:opacity-100">
        <button @click.stop="emit('addNote', currentPath)" class="text-violet-500 font-bold px-1">+</button>
        <button @click.stop="handleDeleteFolder" class="text-red-700 px-1">DEL</button>
      </div>
    </div>

    <!-- Children (Notes and Subfolders) -->
    <div v-show="!name || isOpen" :class="{ 'ml-4 border-l border-gray-800': name }">
      <!-- Notes List -->
      <div v-for="note in notes" :key="note.id" 
          @click="emit('select', note.id)"
          class="note-row p-2 text-sm cursor-pointer rounded mb-0.5 transition-colors"
          :class="currentNoteId === note.id ? 'bg-violet-900/50 text-white' : 'text-gray-400 hover:bg-gray-800'">
        <span class="mr-2">NOTE:</span>
        <span class="note-title font-medium">{{ note.title }}</span>
      </div>

      <!-- Recursive Subfolders -->
      <NoteTreeItem v-for="subName in folders" 
                    :key="subName" 
                    :name="subName" 
                    :node="node[subName]" 
                    :path="currentPath"
                    :level="level + 1"
                    :currentNoteId="currentNoteId"
                    @select="(id) => emit('select', id)"
                    @addNote="(path) => emit('addNote', path)" />
    </div>
  </div>
</template>

<style scoped>
.tree-item { user-select: none; }
</style>
