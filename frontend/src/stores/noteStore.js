import { defineStore } from 'pinia'
import axios from 'axios'

const API_BASE = 'http://localhost:8000/api/v1'

export const useNoteStore = defineStore('notes', {
  state: () => ({
    notes: [],
    folders: [],
    tags: [],
    currentNote: null,
    graphData: { nodes: [], links: [] },
    graphConfig: { repulsion: -150, distance: 100, gravity: 0.1 },
    preferences: JSON.parse(localStorage.getItem('web-obsidian-prefs')) || { 
      theme: 'abate', 
      fontFamily: 'Pretendard', 
      fontSize: 16 
    },
    openTabs: [], // { id, title, isDirty } 형태
    activeTabId: null,
    history: [],
    loading: false,
    confirmDialog: {
      show: false,
      title: '',
      message: '',
      confirmText: 'Confirm',
      onConfirm: null
    }
  }),
  actions: {
    confirm(title, message, onConfirm, confirmText = 'Confirm') {
      this.confirmDialog = { show: true, title, message, onConfirm, confirmText }
    },
    closeConfirm() {
      this.confirmDialog.show = false
    },
    async fetchNotes(q = "") {
      try {
        const [notesRes, foldersRes, tagsRes] = await Promise.all([
          axios.get(`${API_BASE}/notes`, { params: { q } }).catch(() => ({ data: [] })),
          axios.get(`${API_BASE}/folders`).catch(() => ({ data: [] })),
          axios.get(`${API_BASE}/tags`).catch(() => ({ data: [] }))
        ])
        this.notes = notesRes.data || []
        this.folders = foldersRes.data || []
        this.tags = tagsRes.data || []
        
        // 열려있는 탭들의 제목 동기화 (노트 제목 변경 시 대응)
        this.openTabs.forEach(tab => {
          const note = this.notes.find(n => n.id === tab.id)
          if (note) tab.title = note.title
        })
      } catch (e) {
        console.error('Fetch error:', e)
      }
    },
    async openTab(id) {
      const existingTab = this.openTabs.find(t => t.id === id)
      if (!existingTab) {
        const note = this.notes.find(n => n.id === id)
        if (note) {
          this.openTabs.push({ id: note.id, title: note.title, isDirty: false })
        } else {
          // 노트 정보가 목록에 없을 경우 상세 조회 후 추가
          const res = await axios.get(`${API_BASE}/notes/${id}`)
          this.openTabs.push({ id: res.data.id, title: res.data.title, isDirty: false })
        }
      }
      this.activeTabId = id
    },
    closeTab(id) {
      const index = this.openTabs.findIndex(t => t.id === id)
      if (index === -1) return
      
      this.openTabs.splice(index, 1)
      
      // 닫은 탭이 활성 탭이었다면 다른 탭으로 포커스 이동
      if (this.activeTabId === id) {
        if (this.openTabs.length > 0) {
          this.activeTabId = this.openTabs[Math.max(0, index - 1)].id
        } else {
          this.activeTabId = null
          this.currentNote = null
        }
      }
    },
    async fetchNote(id) {
      this.loading = true
      try {
        const res = await axios.get(`${API_BASE}/notes/${id}`)
        this.currentNote = res.data
      } finally {
        this.loading = false
      }
    },
    async saveNote(title, content, folder = "", metadata = null) {
      const res = await axios.post(`${API_BASE}/notes`, { title, content, folder, metadata })
      await this.fetchNotes()
      return res.data
    },
    async deleteNote(id) {
      await axios.delete(`${API_BASE}/notes/${id}`)
      await this.fetchNotes()
      await this.fetchGraph()
      this.currentNote = null
    },
    async fetchGraph(noteId = null) {
      try {
        const res = await axios.get(`${API_BASE}/graph`, { params: { note_id: noteId } })
        this.graphData = res.data || { nodes: [], links: [] }
      } catch (e) {
        this.graphData = { nodes: [], links: [] }
      }
    },
    async createFolder(path) {
      await axios.post(`${API_BASE}/folders`, { path })
      await this.fetchNotes()
    },
    async moveNote(noteId, newFolderPath, newPosition = null) {
      const params = { folder: newFolderPath }
      if (newPosition !== null) params.position = newPosition
      await axios.patch(`${API_BASE}/notes/${noteId}`, null, { params })
      await this.fetchNotes()
    },
    async updateMetadata(noteId, metadata) {
      await axios.patch(`${API_BASE}/notes/${noteId}`, { metadata })
      if (this.currentNote && this.currentNote.id === noteId) {
        this.currentNote.metadata = metadata
      }
    },
    async analyzeContent(content) {
      const res = await axios.post(`${API_BASE}/ai/analyze`, { content })
      return res.data // { metadata, error } 전체 반환
    },
    async fetchPropertyKeys() {
      const res = await axios.get(`${API_BASE}/system/property-keys`)
      return res.data // string[]
    },
    async deleteFolder(id) {
      await axios.delete(`${API_BASE}/folders/${id}`)
      await this.fetchNotes()
      await this.fetchGraph()
    },
    async exportAll() {
      window.location.href = `${API_BASE}/system/export`
    },
    async exportNote(id) {
      window.location.href = `${API_BASE}/notes/${id}/export`
    },
    pushHistory(id) {
      if (this.currentNote && this.currentNote.id !== id) {
        this.history.push(this.currentNote.id)
      }
    },
    popHistory() {
      return this.history.pop()
    }
  }
})
