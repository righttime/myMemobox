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

const emit = defineEmits(['update:modelValue', 'selectNote', 'searchTag'])
const noteStore = useNoteStore()
const lastEmittedValue = ref('')

// 1. 위키링크 & 태그 하이라이터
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
        props: { decorations(state) { return this.getState(state) } }
      })
    ]
  }
})

function findDecorations(doc) {
  const decorations = []
  doc.descendants((node, pos) => {
    if (node.isText) {
      // WikiLinks
      const wikiRegex = /\[\[(.*?)\]\]/g
      let m
      while ((m = wikiRegex.exec(node.text)) !== null) {
        decorations.push(Decoration.inline(pos + m.index, pos + m.index + m[0].length, {
          class: 'wiki-link-decoration text-[var(--accent)] font-bold cursor-pointer hover:underline underline-offset-4 opacity-90',
          'data-title': m[1]
        }))
      }
      // Tags
      const tagRegex = /(?:^|\s)#([a-zA-Z가-힣0-9_]+)/g
      let t
      while ((t = tagRegex.exec(node.text)) !== null) {
        const hashIndex = t.index + t[0].indexOf('#')
        decorations.push(Decoration.inline(pos + hashIndex, pos + hashIndex + t[1].length + 1, {
          class: 'tag-decoration border-b border-[var(--accent)]/30 text-[var(--accent)] px-0.5 mx-0.5 cursor-pointer hover:bg-[var(--accent)]/5'
        }))
      }
    }
  })
  return DecorationSet.create(doc, decorations)
}

// 2. 자동완성
const WikiLinkSuggestion = Extension.create({
  name: 'wikiLinkSuggestion',
  addOptions() {
    return {
      suggestion: {
        char: '[[',
        command: ({ editor, range, props }) => {
          editor.chain().focus().insertContentAt(range, `[[${props.id}]] `).run()
        }
      }
    }
  },
  addProseMirrorPlugins() {
    return [Suggestion({ editor: this.editor, ...this.options.suggestion })]
  }
})

const editor = useEditor({
  content: props.modelValue,
  extensions: [
    StarterKit.configure({ heading: { levels: [1, 2, 3] }, codeBlock: false }),
    Markdown.configure({ html: false, tightLists: true, linkify: true }),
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
            onExit() { popup[0].destroy(); component.destroy() }
          }
        }
      }
    }),
    Placeholder.configure({ placeholder: props.placeholder || 'Write something...' })
  ],
  editorProps: {
    attributes: { class: 'prose prose-invert max-w-none focus:outline-none min-h-[400px] p-4 text-inherit font-sans leading-relaxed' },
    handleDOMEvents: {
      click: (view, event) => {
        // WikiLink 클릭
        const linkTarget = event.target.closest('.wiki-link-decoration')
        if (linkTarget && (event.ctrlKey || event.metaKey)) {
          const title = linkTarget.getAttribute('data-title')
          const targetNote = noteStore.notes.find(n => n.title === title)
          if (targetNote) { emit('selectNote', targetNote.id); return true }
        }
        // Tag 클릭
        const tagTarget = event.target.closest('.tag-decoration')
        if (tagTarget) {
          const tagName = tagTarget.innerText.replace('#', '').trim()
          emit('searchTag', tagName)
          return true
        }
        return false
      }
    }
  },
  onUpdate: ({ editor }) => {
    const markdown = editor.storage.markdown.getMarkdown()
    const cleanMarkdown = markdown.replace(/\\\[/g, '[').replace(/\\\]/g, ']').replace(/\\#/g, '#')
    lastEmittedValue.value = cleanMarkdown
    emit('update:modelValue', cleanMarkdown)
  }
})

watch(() => props.modelValue, (newValue) => {
  if (newValue === lastEmittedValue.value) return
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
.tiptap h1 { @apply text-3xl font-extrabold mb-4 mt-6 border-b border-white/5 pb-2; color: var(--text-n); }
.tiptap h2 { @apply text-2xl font-bold mb-3 mt-5; color: var(--text-n); opacity: 0.9; }
.tiptap h3 { @apply text-xl font-bold mb-2 mt-4; color: var(--text-n); opacity: 0.8; }
.tiptap p { @apply mb-4 leading-relaxed; color: var(--text-n); opacity: 0.85; }
.tiptap ul { @apply list-disc ml-6 mb-4 text-violet-500; }
.tiptap ol { @apply list-decimal ml-6 mb-4 text-violet-500; }
.tiptap strong { @apply text-violet-400 font-bold; }
.tiptap blockquote { @apply border-l-4 border-violet-500 pl-4 italic my-4 text-gray-400 bg-gray-800/30 py-2; }

.wiki-link-decoration { @apply transition-colors duration-200; }
.tag-decoration { @apply transition-all duration-200; }
</style>
