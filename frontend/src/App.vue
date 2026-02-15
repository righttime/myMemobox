<script setup>
import { onMounted, ref, watch, computed } from 'vue'
import { useNoteStore } from './stores/noteStore'
import GraphView from './components/GraphView.vue'
import NoteTreeItem from './components/NoteTreeItem.vue'
import TiptapEditor from './components/TiptapEditor.vue'
import CommandPalette from './components/CommandPalette.vue'
import PropertyEditor from './components/PropertyEditor.vue'
import ConfirmModal from './components/ConfirmModal.vue'

const noteStore = useNoteStore()
const editorTitle = ref('')
const editorContent = ref('')
const editorFolder = ref('')
const editorMetadata = ref({})
const searchQuery = ref('')
const isSettingsOpen = ref(false)
const isCommandPaletteOpen = ref(false)
const sidebarKey = ref(0)
const sidebarTab = ref('files')
const propertyEditorRef = ref(null)

// 레이아웃 사이즈 상태
const sidebarWidth = ref(260)
const contextWidth = ref(300)
const graphHeight = ref(350)
const isResizingLeft = ref(false)
const isResizingRight = ref(false)
const isResizingVertical = ref(false)
const targetX = ref(0)
const targetY = ref(0)
const time = ref(0)
// 15개의 오브 생성 (큰 것 3개 + 작은 것 12개)
const orbs = ref(Array.from({ length: 15 }, (_, i) => ({
  x: Math.random() * window.innerWidth,
  y: Math.random() * window.innerHeight,
  vx: 0,
  vy: 0,
  animX: 0,
  animY: 0,
  size: i < 3 ? [250, 150, 100][i] : 10 + Math.random() * 20,
  speed: i < 3 ? 0.05 - (i * 0.01) : 0.02 + Math.random() * 0.03,
  noiseOffset: Math.random() * 100,
  opacity: i < 3 ? 0.8 : 0.2 + Math.random() * 0.4
})))

// 물리 기반 조명 애니메이션
const animateSpotlight = () => {
  time.value += 0.01
  orbs.value.forEach((orb, i) => {
    // 1. 마우스로 향하는 힘 (인력)
    const dx = targetX.value - orb.x
    const dy = targetY.value - orb.y
    const dist = Math.sqrt(dx * dx + dy * dy)
    
    // 마우스에 너무 가까우면 힘을 약하게 (중심에서 맴돌도록)
    const force = i < 3 ? 0.05 : 0.02
    orb.vx += dx * orb.speed * force
    orb.vy += dy * orb.speed * force
    
    // 2. 무작위 유영 힘 (Wander) - 지터 감소를 위해 더 부드럽게
    orb.vx += Math.sin(time.value * 2 + orb.noiseOffset) * (i < 3 ? 0.05 : 0.2)
    orb.vy += Math.cos(time.value * 2 + orb.noiseOffset) * (i < 3 ? 0.05 : 0.2)
    
    // 3. 마찰력 (속도 감쇄) - 더 부드러운 감속을 위해 0.95
    orb.vx *= 0.95
    orb.vy *= 0.95
    
    // 4. 위치 업데이트
    orb.x += orb.vx
    orb.y += orb.vy
    
    // 5. 최종 표시 좌표 (오브 중심점 보정)
    orb.animX = orb.x - orb.size / 2
    orb.animY = orb.y - orb.size / 2
  })
  requestAnimationFrame(animateSpotlight)
}

const noteTree = computed(() => {
  const tree = { _notes: [] }
  if (noteStore.folders) noteStore.folders.forEach(f => {
    const parts = f.path.split('/').filter(p => p)
    let current = tree
    parts.forEach(part => { if (!current[part]) current[part] = { _notes: [] }; current = current[part] })
  })
  if (noteStore.notes) noteStore.notes.forEach(note => {
    const parts = (note.folder || "").split('/').filter(p => p)
    let current = tree
    parts.forEach(part => { if (!current[part]) current[part] = { _notes: [] }; current = current[part] })
    current._notes.push(note)
  })
  return tree
})

const outline = computed(() => {
  if (!editorContent.value) return []
  return editorContent.value.split('\n').filter(line => line.trim().startsWith('#')).map((line, index) => {
    const match = line.match(/^(#+)\s+(.*)$/)
    return match ? { level: match[1].length, text: match[2], id: `heading-${index}` } : null
  }).filter(Boolean)
})

let searchTimeout
watch(searchQuery, (q) => {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(async () => { await noteStore.fetchNotes(q); sidebarKey.value++ }, 300)
})

watch(() => noteStore.activeTabId, async (newId) => {
  if (newId) {
    await noteStore.fetchNote(newId)
    editorTitle.value = noteStore.currentNote.title
    editorContent.value = noteStore.currentNote.content
    editorFolder.value = noteStore.currentNote.folder || ''
    editorMetadata.value = noteStore.currentNote.metadata || {}
  } else {
    editorTitle.value = editorContent.value = editorFolder.value = ''
    editorMetadata.value = {}
  }
})

onMounted(async () => {
  try {
    await noteStore.fetchNotes()
    if (noteStore.notes.length > 0) await noteStore.openTab(noteStore.notes[0].id)
  } catch (e) { console.error(e) }
  
  animateSpotlight() // 시차 조명 애니메이션 시작
  
  window.addEventListener('mousemove', handleMouseMove)
  window.addEventListener('mouseup', stopResizing)
  window.addEventListener('keydown', (e) => {
    if (e.ctrlKey && e.key === 'p') { e.preventDefault(); isCommandPaletteOpen.value = true }
    if (e.ctrlKey && e.key === 's') { e.preventDefault(); handleSave() }
    if (e.altKey && e.key === 'w') { e.preventDefault(); if (noteStore.activeTabId) noteStore.closeTab(noteStore.activeTabId) }
  })
})

const handleMouseMove = (e) => {
  targetX.value = e.clientX
  targetY.value = e.clientY
  
  if (isResizingLeft.value) sidebarWidth.value = Math.max(150, Math.min(500, e.clientX))
  if (isResizingRight.value) contextWidth.value = Math.max(200, Math.min(600, window.innerWidth - e.clientX))
  if (isResizingVertical.value) {
    const sidebarRect = document.querySelector('.right-sidebar').getBoundingClientRect()
    graphHeight.value = Math.max(100, Math.min(window.innerHeight - 100, e.clientY - sidebarRect.top))
  }
}
const stopResizing = () => { isResizingLeft.value = isResizingRight.value = isResizingVertical.value = false; document.body.style.cursor = 'default' }

const handleSave = async () => {
  if (!editorTitle.value) return
  try {
    const saved = await noteStore.saveNote(editorTitle.value, editorContent.value, editorFolder.value, editorMetadata.value)
    await Promise.all([noteStore.fetchNotes(searchQuery.value), noteStore.fetchGraph()])
    if (noteStore.activeTabId === null) await noteStore.openTab(saved.id)
    sidebarKey.value++
  } catch (error) { console.error('Save failed:', error) }
}

const handleMetadataUpdate = (newMetadata) => { editorMetadata.value = newMetadata }

const magicInference = () => {
  if (propertyEditorRef.value && editorContent.value) propertyEditorRef.value.inferFromContent(editorContent.value)
}

const handleDelete = () => {
  if (!noteStore.currentNote) return
  noteStore.confirm(
    'Delete Note',
    `Are you sure you want to delete "${noteStore.currentNote.title}"? This action cannot be undone.`,
    async () => {
      const id = noteStore.currentNote.id
      await noteStore.deleteNote(id)
      noteStore.closeTab(id)
      await noteStore.fetchNotes(searchQuery.value)
      sidebarKey.value++
    },
    'Delete'
  )
}

const createNewNote = () => {
  noteStore.activeTabId = null
  noteStore.currentNote = null
  editorTitle.value = editorContent.value = editorFolder.value = ''
  editorMetadata.value = {}
}

const createNewFolder = async () => {
  const name = prompt('New folder name:')
  if (name) { await noteStore.createFolder(name); editorFolder.value = name; sidebarKey.value++ }
}

const handleSelectNote = async (id) => {
  if (typeof id === 'string' && id.startsWith('tag:')) {
    const tagName = id.replace('tag:', '')
    searchQuery.value = `#${tagName}`
    sidebarTab.value = 'files'
  } else {
    await noteStore.openTab(id)
  }
}

const handleTagClick = (tagName) => { searchQuery.value = `#${tagName}` }

const handleCommand = (cmd) => {
  if (cmd.action === 'createNote') createNewNote()
  else if (cmd.action === 'deleteNote') handleDelete()
  else if (cmd.action === 'openNote') handleSelectNote(cmd.id)
}

const appStyle = computed(() => {
  const fontSize = (noteStore.preferences?.fontSize || 16) + 'px'
  const fontMap = {
    'Pretendard': "'Pretendard', sans-serif",
    'Inter': "'Inter', sans-serif",
    'Roboto Mono': "'Roboto Mono', monospace",
    'Nanum Myeongjo': "'Nanum Myeongjo', serif"
  }
  const fontFamily = fontMap[noteStore.preferences.fontFamily] || fontMap.Pretendard
  return { fontSize, fontFamily }
})

// 설정 저장 로직
watch(() => noteStore.preferences, (prefs) => {
  localStorage.setItem('web-obsidian-prefs', JSON.stringify(prefs))
}, { deep: true })

// 테마 변수 주입 (색상 팩)
watch(() => noteStore.preferences.theme, (theme) => {
  const root = document.documentElement
  const themeMap = {
    'abecedarium': { bp: '#111111', bs: '#1a1a1a', bt: '#262626', tx: '#e0e0e0', ac: '#A33B3B', sp: 'rgba(163, 59, 59, 0.08)' },
    'arcane': { bp: '#161b22', bs: '#0d1117', bt: '#21262d', tx: '#c9d1d9', ac: '#88c0d4', sp: 'rgba(136, 192, 212, 0.15)' },
    'baseline': { bp: '#1B2631', bs: '#181B21', bt: '#2E4053', tx: '#FFFFFF', ac: '#007BFF', sp: 'rgba(0, 123, 255, 0.12)' },
    'nord': { bp: '#2E3440', bs: '#3B4252', bt: '#4C566A', tx: '#D8DEE9', ac: '#88C0D0', sp: 'rgba(136, 192, 208, 0.12)' },
    'dark': { bp: '#1E1E1E', bs: '#252525', bt: '#333333', tx: '#E5E7EB', ac: '#7C3AED', sp: 'rgba(124, 58, 237, 0.1)' },
    'abate': { bp: '#FCFCFC', bs: '#F5F5F5', bt: '#EDEDED', tx: '#2E3338', ac: '#007AFF', sp: 'rgba(0, 122, 255, 0.04)' }
  }
  const colors = themeMap[theme] || themeMap.abecedarium
  root.style.setProperty('--bg-p', colors.bp)
  root.style.setProperty('--bg-s', colors.bs)
  root.style.setProperty('--bg-t', colors.bt)
  root.style.setProperty('--text-n', colors.tx)
  root.style.setProperty('--accent', colors.ac)
  root.style.setProperty('--spotlight-color', colors.sp)
}, { immediate: true })
</script>

<template>

  <div :style="appStyle" class="app-container flex h-screen overflow-hidden select-none p-1 gap-1 transition-all duration-300 relative">

            <!-- Multiple Floating Orbs (Optimized with GPU Acceleration) -->

            <div v-for="(orb, i) in orbs" :key="i"

                 class="spotlight-orb pointer-events-none fixed z-0" 

                 :style="{ 

                   width: `${orb.size * 2}px`,

                   height: `${orb.size * 2}px`,

                   background: `radial-gradient(circle at center, var(--spotlight-color), transparent 70%)`,

                   transform: `translate3d(${orb.animX - orb.size/2}px, ${orb.animY - orb.size/2}px, 0)`,

                   opacity: orb.opacity,

                   willChange: 'transform'

                 }">

            </div>

        

    





    <!-- Left Sidebar -->

    <aside :style="{ width: sidebarWidth + 'px' }" class="sidebar rounded-lg flex flex-col shrink-0 z-10">


      <div class="p-4 flex justify-between items-center h-14 border-b border-white/5">
        <h1 class="logo font-bold text-xs tracking-[0.2em] uppercase opacity-70">HAPPY NOTE</h1>
        <div class="flex gap-1">
          <button @click="createNewFolder" class="icon-btn">📁</button>
          <button @click="createNewNote" class="icon-btn accent">+</button>
        </div>
      </div>

      <div class="flex px-4 gap-2 mb-4">
        <button @click="sidebarTab = 'files'"
          :class="['tab-btn', sidebarTab === 'files' ? 'active' : '']">Files</button>
        <button @click="sidebarTab = 'tags'" :class="['tab-btn', sidebarTab === 'tags' ? 'active' : '']">Tags</button>
      </div>

      <div class="px-4 mb-4">
        <input v-model="searchQuery" placeholder="Quick search..." class="search-input" />
      </div>

      <nav :key="sidebarKey" class="flex-1 overflow-y-auto custom-scrollbar px-2">
        <NoteTreeItem v-if="sidebarTab === 'files'" :node="noteTree" :currentNoteId="noteStore.activeTabId"
          @select="handleSelectNote" @addNote="(p) => { createNewNote(); editorFolder = p; }" />
        <div v-else class="space-y-1">
          <button v-for="tag in noteStore.tags" :key="tag.id" @click="handleTagClick(tag.name)" class="tag-item">
            <span>#{{ tag.name }}</span><span class="count">{{ tag.count }}</span>
          </button>
        </div>
      </nav>

      <div class="p-4 mt-auto">
        <button @click="isSettingsOpen = true" class="settings-btn">SETTINGS</button>
      </div>
    </aside>

    <!-- Resizer -->
    <div @mousedown="isResizingLeft = true" class="resizer-v"></div>

    <!-- Main Workspace -->
    <main class="main-workspace flex-1 flex flex-col min-w-0 rounded-2xl relative overflow-hidden">
      <!-- Tab Bar -->
      <div class="tab-bar flex h-10 px-2 pt-2 gap-1 overflow-x-auto no-scrollbar">
        <div v-for="tab in noteStore.openTabs" :key="tab.id" @click="noteStore.openTab(tab.id)"
          :class="['note-tab', noteStore.activeTabId === tab.id ? 'active' : '']">
          <span class="truncate">{{ tab.title }}</span>
          <button @click.stop="noteStore.closeTab(tab.id)" class="close-tab-btn">✕</button>
        </div>
      </div>

      <!-- Editor Section -->
      <div class="editor-container flex-1 overflow-y-auto no-scrollbar">
        <div class="max-w-5xl mx-auto px-8 py-4">
          <header class="mb-6">
            <div class="folder-path mb-1 uppercase tracking-tighter opacity-30 text-[9px] font-bold">
              {{ editorFolder || 'Root' }}
            </div>
            <div class="flex items-center gap-4">
              <input v-model="editorTitle" placeholder="Note title" class="title-input flex-1" />
              <div class="flex gap-2">
                <button v-if="noteStore.currentNote" @click="handleDelete" class="btn-danger">Delete</button>
                <button @click="handleSave" class="btn-accent">Save</button>
              </div>
            </div>
          </header>

          <PropertyEditor v-if="noteStore.currentNote" ref="propertyEditorRef" :note-id="noteStore.currentNote.id"
            :initial-metadata="editorMetadata" 
            :created-at="noteStore.currentNote.created_at"
            :updated-at="noteStore.currentNote.updated_at"
            @update="handleMetadataUpdate" />

            <div v-if="noteStore.currentNote" class="flex justify-between items-center mb-4">
              <div class="text-[9px] text-red-500/70 font-mono animate-pulse" v-if="propertyEditorRef?.isAnalyzing">
                ⚡ AI is analyzing your thoughts...
              </div>
              <div class="text-[9px] text-orange-500/70 font-mono" v-else-if="propertyEditorRef?.aiError">
                ⚠️ {{ propertyEditorRef.aiError }}
              </div>
              <div class="text-[9px] text-green-500/70 font-bold font-mono animate-bounce" v-else-if="propertyEditorRef?.aiSuccess">
                ✨ Magic applied! New properties added.
              </div>
              <div v-else></div>
              
              <button @click="magicInference" 
                :disabled="propertyEditorRef?.isAnalyzing"
                :class="['magic-btn', propertyEditorRef?.isAnalyzing ? 'opacity-50 cursor-wait' : '']">
                <span>{{ propertyEditorRef?.isAnalyzing ? '⌛ ANALYZING...' : '🪄 MAGIC FILL' }}</span>
              </button>
            </div>

          <TiptapEditor v-model="editorContent" @selectNote="handleSelectNote" @searchTag="handleTagClick" />
        </div>
      </div>
    </main>

    <!-- Resizer -->
    <div @mousedown="isResizingRight = true" class="resizer-v"></div>

    <!-- Right Sidebar -->
    <aside :style="{ width: contextWidth + 'px' }" class="right-sidebar flex flex-col shrink-0 gap-1">
      <section :style="{ height: graphHeight + 'px' }" class="sidebar-card flex-1 min-h-0 flex flex-col p-3">
        <h2 class="section-title">Graph</h2>
        <div class="flex-1 rounded-xl overflow-hidden border border-white/5 mt-2">
          <GraphView @selectNote="handleSelectNote" />
        </div>
      </section>

      <div @mousedown="isResizingVertical = true" class="resizer-h"></div>

      <section class="sidebar-card flex-1 overflow-y-auto p-3 custom-scrollbar">
        <h2 class="section-title">Backlinks</h2>
        <div v-if="noteStore.currentNote?.backlinks?.length" class="space-y-2 mt-2">
          <div v-for="link in noteStore.currentNote.backlinks" :key="link.id" @click="handleSelectNote(link.id)"
            class="backlink-item">
            <div class="title">[[{{ link.title }}]]</div>
            <div class="context">{{ link.context }}</div>
          </div>
        </div>
        <p v-else class="empty-text">No backlinks.</p>

        <h2 class="section-title mt-8">Outline</h2>
        <ul v-if="outline.length" class="space-y-2 mt-2">
          <li v-for="item in outline" :key="item.id" :class="['outline-item', `level-${item.level}`]">{{ item.text }}
          </li>
        </ul>
        <p v-else class="empty-text">No headings.</p>
      </section>
    </aside>

    <!-- Settings -->
    <div v-if="isSettingsOpen" class="modal-overlay" @click.self="isSettingsOpen = false">
      <div class="modal-card">
        <h2 class="text-xl font-bold mb-8 flex justify-between">Settings <button
            @click="isSettingsOpen = false">✕</button></h2>
        <div class="space-y-8">
          <div>
            <label class="modal-label">Theme</label>
            <div class="grid grid-cols-3 gap-2">
              <button v-for="t in ['abecedarium', 'arcane', 'baseline', 'nord', 'dark', 'abate']" :key="t"
                @click="noteStore.preferences.theme = t"
                :class="['theme-opt', noteStore.preferences.theme === t ? 'active' : '']">{{ t }}</button>
            </div>
          </div>
          <div>
            <label class="modal-label">Font Family</label>
            <div class="grid grid-cols-2 gap-2">
              <button v-for="f in ['Pretendard', 'Inter', 'Roboto Mono', 'Nanum Myeongjo']" :key="f"
                @click="noteStore.preferences.fontFamily = f"
                :class="['theme-opt', noteStore.preferences.fontFamily === f ? 'active' : '']"
                :style="{ fontFamily: f === 'Roboto Mono' ? 'monospace' : (f === 'Nanum Myeongjo' ? 'serif' : 'sans-serif') }">
                {{ f }}
              </button>
            </div>
          </div>
          <div>
            <label class="modal-label">Font Size ({{ noteStore.preferences.fontSize }}px)</label>
            <input type="range" v-model.number="noteStore.preferences.fontSize" min="12" max="20" class="range-input" />
          </div>
          <div class="pt-4 border-t border-white/5">
            <label class="modal-label">Data Management</label>
            <button @click="noteStore.exportAll()" class="w-full py-2.5 rounded-lg border border-white/10 hover:border-[var(--accent)] hover:text-[var(--accent)] transition-all text-[10px] font-bold uppercase tracking-widest">
              Export All to ZIP
            </button>
          </div>
        </div>
        <button @click="isSettingsOpen = false" class="modal-close-btn">Close</button>
      </div>
    </div>
    <CommandPalette :isOpen="isCommandPaletteOpen" @close="isCommandPaletteOpen = false" @execute="handleCommand" />
    <ConfirmModal />
  </div>
</template>

<style scoped>
@import "tailwindcss";

/* CSS Variables based styling */
.sidebar {
  background: color-mix(in srgb, var(--bg-s), transparent 40%);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.05);
}

.main-workspace {
  background: color-mix(in srgb, var(--bg-p), transparent 30%);
  backdrop-filter: blur(30px);
  border: 1px solid rgba(255, 255, 255, 0.05);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.3);
}

.sidebar-card {
  background: color-mix(in srgb, var(--bg-s), transparent 40%);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.05);
  border-radius: 1rem;
}

.icon-btn { @apply rounded-lg hover:bg-white/5 transition-all text-sm; width: 32px; height: 32px; display: flex; align-items: center; justify-content: center; }

.icon-btn.accent { border: 1px solid var(--accent); color: var(--accent); background: transparent; font-weight: bold; }

.icon-btn.accent:hover { background: var(--accent); color: var(--bg-p); }



.tab-btn {
  @apply flex-1 py-1.5 rounded-lg text-[10px] font-bold uppercase transition-all text-gray-500 border border-transparent;
}

.tab-btn.active { border-color: var(--accent); color: var(--accent); background: transparent; }



.search-input { @apply w-full bg-white/5 border border-white/5 rounded-lg px-3 py-2 text-xs outline-none transition-all; color: var(--text-n); }

.search-input:focus { border-color: var(--accent); background: color-mix(in srgb, var(--bg-p), transparent 50%); }



.tag-item { @apply w-full flex justify-between px-3 py-2 text-xs text-gray-500 hover:bg-white/5 rounded-lg transition-all; }

.tag-item:hover { color: var(--text-n); }

.tag-item .count { @apply opacity-30 text-[10px]; }



.settings-btn { @apply text-[9px] font-bold text-gray-500 hover:text-[var(--text-n)] tracking-widest uppercase; }



.note-tab { @apply flex items-center px-4 py-2 rounded-t-lg min-w-[120px] cursor-pointer text-[10px] font-bold text-gray-500 bg-black/5 transition-all border-b-2 border-transparent; }

.note-tab.active { background: var(--bg-p); color: var(--accent); border-bottom-color: var(--accent); }



.close-tab-btn {
  @apply ml-auto opacity-0 group-hover:opacity-100 hover:text-red-400 text-[8px];
}

.note-tab:hover .close-tab-btn {
  opacity: 1;
}

.title-input {
  @apply bg-transparent text-4xl font-extrabold outline-none tracking-tight;
  color: var(--text-n);
}

.btn-accent { border: 1px solid var(--accent); color: var(--accent); background: transparent; @apply px-5 py-2 rounded-lg font-bold text-[10px] uppercase transition-all; }

.btn-accent:hover { background: var(--accent); color: var(--bg-p); }

.btn-outline { border: 1px solid rgba(255,255,255,0.1); color: var(--text-m); background: transparent; @apply px-4 py-2 rounded-lg font-bold text-[10px] uppercase transition-all; }

.btn-outline:hover { border-color: var(--text-n); color: var(--text-n); }

.btn-danger { @apply bg-red-900/10 text-red-400 border border-red-900/10 px-4 py-2 rounded-lg text-[10px] font-bold hover:bg-red-900/20 transition-all; }



.section-title {
  @apply text-[10px] font-bold text-gray-500 uppercase tracking-widest;
}

.backlink-item {
  @apply p-3 rounded-xl hover:bg-white/5 border border-transparent transition-all cursor-pointer;
}

.backlink-item .title {
  color: var(--accent);
  @apply font-bold text-[10px] mb-1;
}

.backlink-item .context {
  @apply text-gray-500 italic text-[10px] line-clamp-2 leading-relaxed;
}

.outline-item { @apply text-gray-500 truncate hover:text-[var(--text-n)] transition-colors text-[10px] cursor-pointer; }
.outline-item.level-2 { @apply ml-3; }
.outline-item.level-3 { @apply ml-6; }

.modal-overlay { @apply fixed inset-0 bg-black/40 backdrop-blur-sm flex items-center justify-center z-50 p-4; }
.modal-card { background: var(--bg-s); color: var(--text-n); @apply p-8 rounded-3xl w-96 border border-white/10 shadow-2xl; }
.modal-label { @apply block text-[10px] text-gray-500 mb-3 uppercase font-bold tracking-widest; }
.theme-opt { @apply py-2.5 rounded-lg text-[10px] font-bold border border-white/5 bg-black/5 uppercase transition-all; color: var(--text-n); }
.theme-opt.active { border-color: var(--accent); color: var(--accent); background: transparent; }

.range-input { @apply w-full h-1 bg-black/20 rounded-lg appearance-none cursor-pointer; accent-color: var(--accent); }
.range-input::-webkit-slider-thumb { @apply appearance-none w-3 h-3 rounded-full; background: var(--accent); }

.modal-close-btn { border: 1px solid var(--accent); color: var(--accent); background: transparent; @apply w-full mt-10 py-3 rounded-lg font-bold uppercase tracking-widest text-xs hover:bg-[var(--accent)] hover:text-[var(--bg-p)] transition-all; }


.magic-btn {
  @apply text-[9px] font-bold uppercase tracking-widest py-1.5 px-3 rounded-xl border border-white/5 hover:bg-white/5 transition-all;
  color: var(--accent);
}

.resizer-v {
  @apply w-1 cursor-col-resize hover:bg-white/10 transition-colors;
}

.resizer-h {
  @apply h-1 cursor-row-resize hover:bg-white/10 transition-colors;
}

.empty-text {
  @apply text-[10px] text-gray-600 italic mt-2;
}
</style>
