<script setup>
import { useEditor, EditorContent, VueRenderer } from '@tiptap/vue-3'
import StarterKit from '@tiptap/starter-kit'
import Placeholder from '@tiptap/extension-placeholder'
import { Extension } from '@tiptap/core'
import { Markdown } from 'tiptap-markdown'
import { Plugin, PluginKey } from '@tiptap/pm/state'
import { Decoration, DecorationSet } from '@tiptap/pm/view'
import Suggestion from '@tiptap/suggestion'
import tippy from 'tippy.js'
import { watch, onBeforeUnmount, ref } from 'vue'
import { useNoteStore } from '../stores/noteStore'
import LinkSuggestionList from './LinkSuggestionList.vue'

const props = defineProps({
  modelValue: String,
  placeholder: String
})

const emit = defineEmits(['update:modelValue', 'selectNote'])
const noteStore = useNoteStore()
const lastEmittedValue = ref('')

// 1. 위키링크 & 태그 하이라이터 (Decoration)
const ObsidianHighlighter = Extension.create({
  name: 'obsidianHighlighter',
  addProseMirrorPlugins() {
    return [
      new Plugin({
        key: new PluginKey('obsidianHighlighter'),
        state: {
          init(_, { doc }) { return findDecorations(doc) },
          apply(tr, oldState) {
            if (tr.docChanged) return findDecorations(tr.doc)
            return oldState
          },
        },
        props: {
          decorations(state) { return this.getState(state) },
        },
      }),
    ]
  },
})

function findDecorations(doc) {
  const decorations = []
  doc.descendants((node, pos) => {
    if (node.isText) {
      // WikiLinks [[...]]
      const wikiRegex = /\[\[(.*?)\]\]/g
      let m
      while ((m = wikiRegex.exec(node.text)) !== null) {
        decorations.push(
          Decoration.inline(pos + m.index, pos + m.index + m[0].length, {
            class: 'wiki-link-decoration text-violet-400 font-bold cursor-pointer hover:text-violet-200 underline decoration-violet-500/30 underline-offset-4',
            'data-title': m[1],
          })
        )
      }
      // Tags #tag
      const tagRegex = /(?:^|\s)#([a-zA-Z가-힣0-9_]+)/g
      let t
      while ((t = tagRegex.exec(node.text)) !== null) {
        const hashIndex = t.index + t[0].indexOf('#')
        decorations.push(
          Decoration.inline(pos + hashIndex, pos + hashIndex + t[1].length + 1, {
            class: 'tag-decoration bg-violet-900/30 text-violet-300 px-1 rounded border border-violet-500/20 font-medium mx-0.5',
          })
        )
      }
    }
  })
  return DecorationSet.create(doc, decorations)
}

// 2. 자동완성 확장
const WikiLinkSuggestion = Extension.create({
  name: 'wikiLinkSuggestion',
  addOptions() {
    return {
      suggestion: {
        char: '[[',
        command: ({ editor, range, props }) => {
          editor.chain().focus().insertContentAt(range, `[[${props.id}]] `).run()
        },
      },
    }
  },
  addProseMirrorPlugins() {
    return [Suggestion({ editor: this.editor, ...this.options.suggestion })]
  },
})

const editor = useEditor({
  content: props.modelValue,
  extensions: [
    StarterKit.configure({ 
      heading: { levels: [1, 2, 3] },
      codeBlock: false 
    }),
    // 마크다운 엔진 다시 활성화
    Markdown.configure({
      html: false,
      tightLists: true,
      linkify: true,
    }),
    ObsidianHighlighter,
    WikiLinkSuggestion.configure({
      suggestion: {
        items: ({ query }) => noteStore.notes.filter(item => item.title.toLowerCase().startsWith(query.toLowerCase())).slice(0, 10),
        render: () => {
          let component, popup
          return {
            onStart: (props) => {
              component = new VueRenderer(LinkSuggestionList, { props, editor: props.editor })
              if (!props.clientRect) return
              popup = tippy('body', {
                getReferenceClientRect: props.clientRect, appendTo: () => document.body, content: component.element,
                showOnCreate: true, interactive: true, trigger: 'manual', placement: 'bottom-start', zIndex: 9999
              })
            },
            onUpdate(props) {
              component.updateProps(props)
              if (!props.clientRect) return
              popup[0].setProps({ getReferenceClientRect: props.clientRect })
            },
            onKeyDown(props) {
              if (props.event.key === 'Escape') { popup[0].hide(); return true }
              return component.ref?.onKeyDown(props)
            },
            onExit() { popup[0].destroy(); component.destroy() },
          }
        },
      }
    }),
    Placeholder.configure({ placeholder: props.placeholder || 'Write your thoughts...' }),
  ],
  editorProps: {
    attributes: { class: 'prose prose-invert max-w-none focus:outline-none min-h-[400px] p-4 text-inherit font-sans leading-relaxed' },
    handleDOMEvents: {
      click: (view, event) => {
        const target = event.target.closest('.wiki-link-decoration')
        if (target && (event.ctrlKey || event.metaKey)) {
          const title = target.getAttribute('data-title')
          const targetNote = noteStore.notes.find(n => n.title === title)
          if (targetNote) { emit('selectNote', targetNote.id); return true }
        }
        return false
      }
    }
  },
  onUpdate: ({ editor }) => {
    // [중요] 다시 마크다운 엔진을 사용하여 추출
    const markdown = editor.storage.markdown.getMarkdown()
    
    // [중요] 엔진이 강제로 넣은 이스케이프(\)만 제거하여 깨끗한 마크다운 보장
    const cleanMarkdown = markdown.replace(/\\\[/g, '[').replace(/\\\]/g, ']').replace(/\\#/g, '#')
    
    lastEmittedValue.value = cleanMarkdown
    emit('update:modelValue', cleanMarkdown)
  },
})

watch(() => props.modelValue, (newValue) => {
  if (newValue === lastEmittedValue.value) return
  // 불러올 때도 이스케이프 제거된 깨끗한 상태로 로드
  editor.value.commands.setContent(newValue, false)
  lastEmittedValue.value = newValue
})

onBeforeUnmount(() => { editor.value.destroy() })
</script>

<template>
  <div class="tiptap-editor-container w-full h-full overflow-y-auto relative custom-editor border border-gray-800 rounded-lg bg-black/10 shadow-inner">
    <editor-content :editor="editor" />
  </div>
</template>

<style>
@import "tailwindcss";
@import "tippy.js/dist/tippy.css";

.tiptap p.is-editor-empty:first-child::before { content: attr(data-placeholder); float: left; color: #4b5563; pointer-events: none; height: 0; }

/* 시각적 마크다운 스타일 복구 */
.tiptap h1 { @apply text-3xl font-bold mb-4 mt-6 text-white border-b border-gray-800 pb-2; }
.tiptap h2 { @apply text-2xl font-bold mb-3 mt-5 text-gray-100; }
.tiptap h3 { @apply text-xl font-bold mb-2 mt-4 text-gray-200; }
.tiptap p { @apply mb-4 text-gray-300 leading-relaxed; }
.tiptap ul { @apply list-disc ml-6 mb-4 text-violet-500; }
.tiptap ol { @apply list-decimal ml-6 mb-4 text-violet-500; }
.tiptap strong { @apply text-violet-400 font-bold; }
.tiptap blockquote { @apply border-l-4 border-violet-500 pl-4 italic my-4 text-gray-400 bg-gray-800/30 py-2; }

.wiki-link-decoration { @apply transition-colors duration-200; }
.tag-decoration { @apply transition-all duration-200; }
</style>
