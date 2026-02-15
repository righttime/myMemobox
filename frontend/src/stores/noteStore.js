import { defineStore } from 'pinia'
import axios from 'axios'

const API_BASE = 'http://localhost:8000/api/v1'

export const useNoteStore = defineStore('notes', {
  state: () => ({
    notes: [],
    folders: [],
    currentNote: null,
    graphData: { nodes: [], links: [] },
    graphConfig: { repulsion: -150, distance: 100, gravity: 0.1 },
    preferences: { theme: 'dark', fontFamily: 'sans-serif', fontSize: 16 },
    history: [],
    loading: false
  }),
  actions: {
    async fetchNotes(q = "") {
      try {
        const [notesRes, foldersRes] = await Promise.all([
          axios.get(`${API_BASE}/notes`, { params: { q } }).catch(() => ({ data: [] })),
          axios.get(`${API_BASE}/folders`).catch(() => ({ data: [] }))
        ])
        this.notes = notesRes.data || []
        this.folders = foldersRes.data || []
      } catch (e) {
        console.error('Fetch error:', e)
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
    async saveNote(title, content, folder = "") {
      const res = await axios.post(`${API_BASE}/notes`, { title, content, folder })
      await this.fetchNotes()
      return res.data
    },
    async deleteNote(id) {
      await axios.delete(`${API_BASE}/notes/${id}`)
      await this.fetchNotes()
      await this.fetchGraph()
      this.currentNote = null
    },
    async fetchGraph() {
      try {
        const res = await axios.get(`${API_BASE}/graph`)
        this.graphData = res.data || { nodes: [], links: [] }
      } catch (e) {
        this.graphData = { nodes: [], links: [] }
      }
    },
    async createFolder(path) {
      await axios.post(`${API_BASE}/folders`, { path })
      await this.fetchNotes()
    },
    async deleteFolder(id) {
      await axios.delete(`${API_BASE}/folders/${id}`)
      await this.fetchNotes()
      await this.fetchGraph()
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
