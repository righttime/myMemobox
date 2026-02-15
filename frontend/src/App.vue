<script setup>
import { onMounted, ref, watch, computed } from 'vue'
import { useNoteStore } from './stores/noteStore'
import GraphView from './components/GraphView.vue'
import NoteTreeItem from './components/NoteTreeItem.vue'
import TiptapEditor from './components/TiptapEditor.vue'
import CommandPalette from './components/CommandPalette.vue'

const noteStore = useNoteStore()
const editorTitle = ref('')
const editorContent = ref('')
const editorFolder = ref('')
const searchQuery = ref('') // 검색어 상태
const isSettingsOpen = ref(false)
const isCommandPaletteOpen = ref(false)
const sidebarKey = ref(0)

// 레이아웃 사이즈 상태
const sidebarWidth = ref(260)
const contextWidth = ref(300)
const graphHeight = ref(350)

const isResizingLeft = ref(false)
const isResizingRight = ref(false)
const isResizingVertical = ref(false)

// 폴더 트리 생성 로직
const noteTree = computed(() => {
  const tree = { _notes: [] }
  if (!noteStore.folders && !noteStore.notes) return tree
  if (noteStore.folders) {
    noteStore.folders.forEach(f => {
      const parts = f.path.split('/').filter(p => p)
      let current = tree
      parts.forEach(part => {
        if (!current[part]) current[part] = { _notes: [] }
        current = current[part]
      })
    })
  }
  if (noteStore.notes) {
    noteStore.notes.forEach(note => {
      const parts = (note.folder || "").split('/').filter(p => p)
      let current = tree
      parts.forEach(part => {
        if (!current[part]) current[part] = { _notes: [] }
        current = current[part]
      })
      current._notes.push(note)
    })
  }
  return tree
})

// 검색어 변경 감지 및 API 호출 (Debounce 적용)
let searchTimeout
watch(searchQuery, (newQuery) => {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(async () => {
    await noteStore.fetchNotes(newQuery)
    sidebarKey.value++ // 검색 후 트리 강제 재렌더링
  }, 300)
})

// 노트 목록 자체가 바뀔 때도 트리 갱신 보장
watch(() => noteStore.notes, () => {
  sidebarKey.value++
}, { deep: true })

onMounted(async () => {
  try {
    await noteStore.fetchNotes()
    if (noteStore.notes.length > 0) {
      selectNote(noteStore.notes[0].id, false)
    }
  } catch (e) {
    console.error('Initial load failed:', e)
  }
  window.addEventListener('mousemove', handleMouseMove)
  window.addEventListener('mouseup', stopResizing)
  window.addEventListener('keydown', handleGlobalKeydown)
})

const handleGlobalKeydown = (e) => {
  if (e.ctrlKey && e.key === 'p') { e.preventDefault(); isCommandPaletteOpen.value = true }
  if (e.ctrlKey && e.key === 's') { e.preventDefault(); handleSave() }
}

const handleCommand = (cmd) => {
  switch (cmd.action) {
    case 'createNewNote': createNewNote(); break
    case 'createNewFolder': createNewFolder(); break
    case 'toggleTheme': noteStore.preferences.theme = noteStore.preferences.theme === 'light' ? 'dark' : 'light'; break
    case 'openSettings': isSettingsOpen.value = true; break
    case 'openNote': selectNote(cmd.payload); break
  }
}

const handleMouseMove = (e) => {
  if (isResizingLeft.value) sidebarWidth.value = Math.max(150, Math.min(500, e.clientX))
  if (isResizingRight.value) {
    const newWidth = window.innerWidth - e.clientX
    contextWidth.value = Math.max(200, Math.min(600, newWidth))
  }
  if (isResizingVertical.value) {
    const sidebarRect = document.querySelector('aside:last-child').getBoundingClientRect()
    graphHeight.value = Math.max(100, Math.min(window.innerHeight - 100, e.clientY - sidebarRect.top))
  }
}

const stopResizing = () => {
  isResizingLeft.value = isResizingRight.value = isResizingVertical.value = false
  document.body.style.cursor = 'default'
}

const startResizingLeft = () => { isResizingLeft.value = true; document.body.style.cursor = 'col-resize' }
const startResizingRight = () => { isResizingRight.value = true; document.body.style.cursor = 'col-resize' }
const startResizingVertical = () => { isResizingVertical.value = true; document.body.style.cursor = 'row-resize' }

const selectNote = async (id, shouldPushHistory = true) => {
  if (shouldPushHistory) noteStore.pushHistory(id)
  await noteStore.fetchNote(id)
  editorTitle.value = noteStore.currentNote.title
  editorContent.value = noteStore.currentNote.content
  editorFolder.value = noteStore.currentNote.folder || ''
}

const goBack = () => {
  const prevId = noteStore.popHistory()
  if (prevId) selectNote(prevId, false)
}

const handleSave = async () => {
  if (!editorTitle.value) return
  try {
    const savedNote = await noteStore.saveNote(editorTitle.value, editorContent.value, editorFolder.value)
    await Promise.all([noteStore.fetchNotes(searchQuery.value), noteStore.fetchGraph()])
    sidebarKey.value++
    if (!noteStore.currentNote || noteStore.currentNote.id !== savedNote.id) {
      await noteStore.fetchNote(savedNote.id)
    }
  } catch (error) {
    console.error('Save failed:', error)
  }
}

const handleDelete = async () => {
  if (!noteStore.currentNote) return
  if (confirm(`Delete "${noteStore.currentNote.title}"?`)) {
    await noteStore.deleteNote(noteStore.currentNote.id)
    editorTitle.value = editorContent.value = editorFolder.value = ''
    await Promise.all([noteStore.fetchNotes(searchQuery.value), noteStore.fetchGraph()])
    sidebarKey.value++
  }
}

const createNewNote = () => {
  noteStore.currentNote = null
  editorTitle.value = editorContent.value = editorFolder.value = ''
}

const createNewFolder = async () => {
  const folderName = prompt('Enter new folder name (e.g. Project/Docs):')
  if (folderName) {
    await noteStore.createFolder(folderName)
    editorFolder.value = folderName
    sidebarKey.value++
  }
}

const addNoteToFolder = (path) => {
  noteStore.currentNote = null
  editorTitle.value = editorContent.value = ''
  editorFolder.value = path
}

const appStyle = computed(() => {
  const prefs = noteStore.preferences
  const fonts = { 'sans-serif': 'Inter, sans-serif', 'serif': 'Georgia, serif', 'monospace': 'JetBrains Mono, monospace' }
  const themes = {
    'dark': { bg: '#1E1E1E', text: '#E5E7EB', sidebar: '#252525' },
    'light': { bg: '#FFFFFF', text: '#1F2937', sidebar: '#F3F4F6' },
    'obsidian': { bg: '#0F0F0F', text: '#D4D4D4', sidebar: '#161616' }
  }
  const theme = themes[prefs.theme] || themes.dark
  return { backgroundColor: theme.bg, color: theme.text, fontFamily: fonts[prefs.fontFamily], fontSize: prefs.fontSize + 'px' }
})
</script>

<template>
  <div :style="appStyle" class="flex h-screen overflow-hidden select-none transition-colors duration-300">
    <!-- Left Sidebar -->
    <aside :style="{ width: sidebarWidth + 'px' }" class="border-r border-gray-700 flex flex-col shrink-0">
      <div class="p-4 border-b border-gray-700 flex justify-between items-center h-16 shrink-0">
        <h1 class="font-bold text-violet-400 truncate">Web Obsidian</h1>
        <div class="flex gap-2">
          <button id="btn-new-folder" @click="createNewFolder" title="New Folder" class="text-xs bg-gray-700 px-2 py-1 rounded hover:bg-gray-600">📁+</button>
          <button id="btn-new-note" @click="createNewNote" title="New Note" class="text-sm bg-violet-600 px-2 py-1 rounded hover:bg-violet-500">+</button>
        </div>
      </div>
      
      <!-- Search Bar -->
      <div class="px-4 py-2 border-b border-gray-800">
        <input v-model="searchQuery" placeholder="Search title or content..." 
               class="w-full bg-gray-900 border border-gray-700 rounded px-2 py-1 text-xs focus:border-violet-500 outline-none" />
      </div>

      <nav :key="sidebarKey" class="flex-1 overflow-y-auto p-2">
        <div v-if="!noteStore.notes.length && !noteStore.folders.length" class="p-4 text-xs text-gray-500 italic text-center">No items found.</div>
        <NoteTreeItem v-else :node="noteTree" :currentNoteId="noteStore.currentNote?.id" @select="selectNote" @addNote="addNoteToFolder" />
      </nav>
      <div class="p-4 border-t border-gray-700">
        <button @click="isSettingsOpen = true" class="text-xs text-gray-500 hover:text-gray-300 flex items-center gap-2">⚙️ Settings</button>
      </div>
    </aside>

    <div @mousedown="startResizingLeft" class="w-1 hover:bg-violet-600 cursor-col-resize transition-colors shrink-0"></div>

    <!-- Main Editor -->
    <main class="flex-1 flex flex-col border-r border-gray-700 min-w-0">
      <header class="px-4 py-2 border-b border-gray-700 flex flex-col h-20 shrink-0 justify-center">
        <div class="flex items-center text-xs text-gray-500 mb-1">
          <button v-if="noteStore.history.length > 0" @click="goBack" class="mr-3 text-violet-400 hover:text-violet-300 font-bold">← Back</button>
          <span class="mr-2 font-semibold">Folder:</span>
          <input v-model="editorFolder" placeholder="e.g. Project/Work" class="bg-transparent focus:outline-none flex-1 italic" />
        </div>
        <div class="flex justify-between items-center gap-4">
          <input v-model="editorTitle" placeholder="Note Title" class="bg-transparent text-xl font-bold focus:outline-none flex-1 min-w-0" />
          <div class="flex gap-2 shrink-0">
            <button v-if="noteStore.currentNote" @click="handleDelete" class="bg-red-900/50 text-red-400 border border-red-900 px-3 py-1.5 rounded hover:bg-red-900 hover:text-white transition-colors text-xs font-semibold">Delete</button>
            <button @click="handleSave" class="bg-violet-600 px-3 py-1.5 rounded text-white hover:bg-violet-500 transition-colors text-xs font-semibold whitespace-nowrap">Save (Ctrl+S)</button>
          </div>
        </div>
      </header>
      <section class="flex-1 p-4 overflow-hidden">
        <TiptapEditor v-model="editorContent" @selectNote="selectNote" placeholder="Write your knowledge here..." />
      </section>
    </main>

    <div @mousedown="startResizingRight" class="w-1 hover:bg-violet-600 cursor-col-resize transition-colors shrink-0"></div>

    <!-- Right Sidebar -->
    <aside :style="{ width: contextWidth + 'px' }" class="flex flex-col shrink-0">
      <section :style="{ height: graphHeight + 'px' }" class="p-4 border-b border-gray-700 flex flex-col shrink-0 min-h-0">
        <h2 class="text-sm font-semibold text-gray-400 mb-4 uppercase tracking-wider h-4 shrink-0">Graph View</h2>
        <div class="flex-1 bg-gray-900 rounded overflow-hidden mt-4">
          <GraphView @selectNote="selectNote" />
        </div>
      </section>
      <div @mousedown="startResizingVertical" class="h-1 hover:bg-violet-600 cursor-row-resize transition-colors shrink-0"></div>
      <section class="flex-1 p-4 overflow-y-auto min-h-0 text-sm text-gray-300">
        <h2 class="text-sm font-semibold text-gray-400 mb-4 uppercase tracking-wider">Backlinks</h2>
        <ul v-if="noteStore.currentNote?.backlinks?.length">
          <li v-for="link in noteStore.currentNote.backlinks" :key="link.id" @click="selectNote(link.id)" class="group mb-4 cursor-pointer p-2 rounded hover:bg-gray-800 border border-transparent hover:border-gray-700">
            <div class="text-violet-400 font-bold mb-1 group-hover:underline">[[{{ link.title }}]]</div>
            <div class="text-xs text-gray-500 italic leading-relaxed line-clamp-2">{{ link.context }}</div>
          </li>
        </ul>
        <p v-else class="text-gray-600 italic">No backlinks found.</p>
      </section>
    </aside>

    <!-- Settings Modal -->
    <div v-if="isSettingsOpen" class="fixed inset-0 bg-black/60 flex items-center justify-center z-50" @click.self="isSettingsOpen = false">
      <div class="bg-gray-800 p-6 rounded-xl w-96 border border-gray-700 shadow-2xl text-gray-200">
        <h2 class="text-xl font-bold mb-6 flex justify-between">Settings<button @click="isSettingsOpen = false" class="text-gray-500 hover:text-white">&times;</button></h2>
        <div class="space-y-6">
          <div><label class="block text-sm text-gray-400 mb-2 font-semibold">Theme</label>
            <div class="flex gap-2"><button v-for="t in ['dark', 'light', 'obsidian']" :key="t" @click="noteStore.preferences.theme = t" :class="['flex-1 py-2 rounded capitalize text-sm border', noteStore.preferences.theme === t ? 'bg-violet-600 border-violet-400' : 'bg-gray-700 border-gray-600']">{{ t }}</button></div>
          </div>
          <div><label class="block text-sm text-gray-400 mb-2 font-semibold">Font Style</label>
            <select v-model="noteStore.preferences.fontFamily" class="w-full bg-gray-700 border border-gray-600 rounded p-2 text-sm focus:outline-none"><option value="sans-serif">Sans Serif</option><option value="serif">Serif</option><option value="monospace">Monospace</option></select>
          </div>
          <div><label class="block text-sm text-gray-400 mb-2 font-semibold">Font Size: {{ noteStore.preferences.fontSize }}px</label><input type="range" v-model.number="noteStore.preferences.fontSize" min="12" max="24" step="1" class="w-full accent-violet-600" /></div>
        </div>
        <button @click="isSettingsOpen = false" class="w-full mt-8 bg-violet-600 py-2 rounded font-bold hover:bg-violet-500">Close</button>
      </div>
    </div>
    <CommandPalette :isOpen="isCommandPaletteOpen" @close="isCommandPaletteOpen = false" @execute="handleCommand" />
  </div>
</template>

<style>
@import "tailwindcss";
.select-none { user-select: none; }
.select-text { user-select: text; }
</style>
