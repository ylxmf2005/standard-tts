import { defineConfig } from 'vitepress'

export default defineConfig({
  title: "Standard-TTS",
  description: "Unified Python TTS Library",

  themeConfig: {
    nav: [
      { text: 'Guide', link: '/guide/getting-started' },
      { text: 'Adapters', link: '/adapters/' },
      { text: 'API', link: '/api/' },
    ],

    sidebar: {
      '/guide/': [
        {
          text: 'Introduction',
          items: [
            { text: 'Getting Started', link: '/guide/getting-started' },
            { text: 'Installation', link: '/guide/installation' },
          ]
        },
        {
          text: 'Features',
          items: [
            { text: 'Streaming', link: '/guide/streaming' },
            { text: 'Voice Cloning', link: '/guide/voice-cloning' },
            { text: 'Caching', link: '/guide/caching' },
            { text: 'Error Handling', link: '/guide/error-handling' },
          ]
        }
      ],
      '/adapters/': [
        {
          text: 'Cloud',
          items: [
            { text: 'OpenAI', link: '/adapters/openai' },
            { text: 'Azure', link: '/adapters/azure' },
            { text: 'Google Cloud', link: '/adapters/google' },
            { text: 'ElevenLabs', link: '/adapters/elevenlabs' },
            { text: 'Amazon Polly', link: '/adapters/polly' },
            { text: 'Fish Audio', link: '/adapters/fish' },
          ]
        },
        {
          text: 'Free / Local',
          items: [
            { text: 'Edge TTS', link: '/adapters/edge' },
            { text: 'Coqui TTS', link: '/adapters/coqui' },
            { text: 'Sherpa-ONNX', link: '/adapters/sherpa-onnx' },
          ]
        }
      ],
      '/api/': [
        {
          text: 'Reference',
          items: [
            { text: 'TTS Class', link: '/api/tts' },
            { text: 'Types', link: '/api/types' },
            { text: 'Exceptions', link: '/api/exceptions' },
          ]
        }
      ]
    },

    socialLinks: [
      { icon: 'github', link: 'https://github.com/standard-tts/standard-tts' }
    ],

    search: {
      provider: 'local'
    },

    footer: {
      message: 'Released under the MIT License.',
    }
  }
})
