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
const isDragOverFolder = ref(false)
const dragOverNoteId = ref(null) // 현재 마우스가 올라간 노트 ID

const folders = computed(() => {
  if (!props.node) return []
  return Object.keys(props.node).filter(key => key !== '_notes')
})

const notes = computed(() => {
  if (!props.node) return []
  return [...(props.node._notes || [])].sort((a, b) => {
    // 1. position 기준 오름차순
    if ((a.position || 0) !== (b.position || 0)) {
      return (a.position || 0) - (b.position || 0)
    }
    // 2. position이 같으면 updated_at 기준 내림차순 (최신순)
    return new Date(b.updated_at) - new Date(a.updated_at)
  })
})

const currentPath = computed(() => {
  if (!props.name) return ''
  return props.path ? `${props.path}/${props.name}` : props.name
})

const toggleFolder = () => { isOpen.value = !isOpen.value }

// --- Drag & Drop Handlers ---

const onDragStart = (event, noteId) => {
  event.dataTransfer.setData('noteId', noteId)
  event.dataTransfer.effectAllowed = 'move'
}

// 폴더 드래그 핸들러
const onFolderDragOver = (event) => {
  event.preventDefault()
  isDragOverFolder.value = true
}
const onFolderDrop = async (event) => {
  event.preventDefault()
  isDragOverFolder.value = false
  const noteId = event.dataTransfer.getData('noteId')
  if (noteId) {
    await noteStore.moveNote(noteId, currentPath.value)
  }
}

// 노트 위 드래그 핸들러 (순서 변경)
const onNoteDragOver = (event, targetNoteId) => {
  event.preventDefault()
  event.stopPropagation()
  dragOverNoteId.value = targetNoteId
}
const onNoteDrop = async (event, targetNote) => {
  event.preventDefault()
  event.stopPropagation()
  dragOverNoteId.value = null
  const draggedNoteId = event.dataTransfer.getData('noteId')
  
  if (draggedNoteId && draggedNoteId !== targetNote.id) {
    // 타겟 노트의 위치로 이동 (단순화: 타겟 노드의 position과 동일하게 설정)
    // 서버에서 동일 position일 경우 updated_at으로 2차 정렬하므로 위치가 바뀜
    await noteStore.moveNote(draggedNoteId, currentPath.value, targetNote.position)
  }
}

const handleDeleteFolder = () => {
  if (!props.name) return
  noteStore.confirm(
    'Delete Folder',
    `Delete folder "${props.name}" and all its contents?`,
    async () => {
      const folder = noteStore.folders.find(f => f.path === currentPath.value)
      if (folder) {
        await noteStore.deleteFolder(folder.id)
      }
    },
    'Delete Folder'
  )
}
</script>

<template>
  <div class="tree-item" v-if="node">
    <!-- Folder Row -->
    <div v-if="name" 
         class="folder-row group flex items-center justify-between p-1 cursor-pointer rounded-lg transition-all"
         :class="[isDragOverFolder ? 'bg-[var(--accent)]/10 scale-[1.01]' : 'hover:bg-white/5']"
         @click="toggleFolder"
         @dragover="onFolderDragOver"
         @dragleave="isDragOverFolder = false"
         @drop="onFolderDrop">
      <div class="flex items-center gap-1 overflow-hidden">
        <span class="text-[7px] opacity-30 transition-transform duration-200" :class="{ 'rotate-90': isOpen }">▶</span>
        <span class="text-[11px]">📁</span>
        <span class="text-[11px] font-bold text-[var(--text-n)] opacity-70 truncate tracking-tight">{{ name }}</span>
      </div>
      <div class="flex gap-0.5 opacity-0 group-hover:opacity-100 transition-opacity">
        <button @click.stop="emit('addNote', currentPath)" class="text-[var(--accent)] text-[10px] font-bold px-1.5 hover:bg-white/10 rounded">+</button>
        <button @click.stop="handleDeleteFolder" class="text-red-500/50 text-[9px] px-1.5 hover:bg-red-500/10 hover:text-red-500 rounded">🗑️</button>
      </div>
    </div>

    <!-- Children Area -->
    <div v-show="!name || isOpen" 
         :class="{ 'ml-2 pl-1 border-l border-white/5': name }"
         @dragover="name ? null : onFolderDragOver" 
         @drop="name ? null : onFolderDrop">
      
      <!-- Notes List (Reorderable) -->
      <div v-for="note in notes" :key="note.id" 
          @click="emit('select', note.id)"
          draggable="true"
          @dragstart="onDragStart($event, note.id)"
          @dragover="onNoteDragOver($event, note.id)"
          @dragleave="dragOverNoteId = null"
          @drop="onNoteDrop($event, note)"
          class="note-row p-1 text-[11px] cursor-grab active:cursor-grabbing rounded-lg mb-0.5 transition-all border-t border-transparent"
          :class="[
            currentNoteId === note.id ? 'bg-[var(--accent)] text-[var(--bg-p)] font-bold shadow-md' : 'text-[var(--text-n)] opacity-50 hover:bg-white/5 hover:opacity-100',
            dragOverNoteId === note.id ? 'border-[var(--accent)] bg-[var(--accent)]/5' : ''
          ]">
        <span class="mr-1 opacity-20 text-[9px]">📄</span>
        <span class="note-title truncate">{{ note.title }}</span>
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
@import "tailwindcss";

.tree-item { user-select: none; }
.note-row { position: relative; }
/* 드래그 오버 시 상단에 선 표시 (삽입 위치 시각화) */
.note-row.border-violet-500::before {
  content: '';
  position: absolute;
  top: -2px;
  left: 0;
  right: 0;
  height: 2px;
  @apply bg-violet-500 shadow-[0_0_8px_rgba(139,92,246,0.8)];
}
</style>
