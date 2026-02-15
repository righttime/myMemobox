<script setup>
import { useNoteStore } from '../stores/noteStore'

const noteStore = useNoteStore()

const handleConfirm = () => {
  if (noteStore.confirmDialog.onConfirm) {
    noteStore.confirmDialog.onConfirm()
  }
  noteStore.closeConfirm()
}
</script>

<template>
  <div v-if="noteStore.confirmDialog.show" class="fixed inset-0 bg-black/40 backdrop-blur-sm flex items-center justify-center z-[100] p-4" @click.self="noteStore.closeConfirm()">
    <div class="bg-[var(--bg-s)] p-6 rounded-2xl w-80 border border-white/10 text-[var(--text-n)] shadow-2xl scale-in">
      <h3 class="text-sm font-bold mb-2 text-[var(--accent)] uppercase tracking-wider">{{ noteStore.confirmDialog.title }}</h3>
      <p class="text-xs opacity-60 mb-6 leading-relaxed">{{ noteStore.confirmDialog.message }}</p>
      
      <div class="flex gap-2">
        <button @click="noteStore.closeConfirm()" class="flex-1 py-2 rounded-xl bg-white/5 hover:bg-white/10 text-[10px] font-bold uppercase transition-all">Cancel</button>
        <button @click="handleConfirm" class="flex-1 py-2 rounded-xl bg-red-500/80 hover:bg-red-500 text-white text-[10px] font-bold uppercase shadow-lg shadow-red-500/20 transition-all">
          {{ noteStore.confirmDialog.confirmText }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.scale-in {
  animation: scaleIn 0.2s ease-out;
}
@keyframes scaleIn {
  from { opacity: 0; transform: scale(0.95); }
  to { opacity: 1; transform: scale(1); }
}
</style>
