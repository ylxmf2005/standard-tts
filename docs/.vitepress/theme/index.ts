import DefaultTheme from 'vitepress/theme'
import Capabilities from '../components/Capabilities.vue'
import Voices from '../components/Voices.vue'
import Formats from '../components/Formats.vue'
import Limitations from '../components/Limitations.vue'

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component('Capabilities', Capabilities)
    app.component('Voices', Voices)
    app.component('Formats', Formats)
    app.component('Limitations', Limitations)
  }
}
