<script setup>
import { ref } from 'vue'

const props = defineProps({
  items: Array,
  command: Function,
})

const selectedIndex = ref(0)

const selectItem = (index) => {
  const item = props.items[index]
  if (item) {
    props.command({ id: item.title })
  }
}

defineExpose({
  onKeyDown: ({ event }) => {
    if (event.key === 'ArrowUp') {
      selectedIndex.value = ((selectedIndex.value + props.items.length - 1) % props.items.length)
      return true
    }
    if (event.key === 'ArrowDown') {
      selectedIndex.value = ((selectedIndex.value + 1) % props.items.length)
      return true
    }
    if (event.key === 'Enter') {
      selectItem(selectedIndex.value)
      return true
    }
    return false
  },
})
</script>

<template>
  <div class="bg-gray-800 border border-gray-700 rounded-lg shadow-xl overflow-hidden min-w-[200px]">
    <template v-if="items.length">
      <button
        v-for="(item, index) in items"
        :key="index"
        @click="selectItem(index)"
        :class="[
          'flex w-full items-center px-3 py-2 text-sm text-left transition-colors',
          index === selectedIndex ? 'bg-violet-600 text-white' : 'text-gray-300 hover:bg-gray-700'
        ]"
      >
        📄 {{ item.title }}
      </button>
    </template>
    <div v-else class="px-3 py-2 text-sm text-gray-500 italic">
      No notes found
    </div>
  </div>
</template>
