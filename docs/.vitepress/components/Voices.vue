<script setup>
import adaptersData from '../data/adapters.json'

const props = defineProps({
  engine: {
    type: String,
    required: true
  }
})

const adapter = adaptersData.adapters[props.engine]
const voices = adapter?.voices
</script>

<template>
  <div v-if="voices && voices.length" class="voices">
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Name</th>
          <th>Gender</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="voice in voices" :key="voice.id">
          <td><code>{{ voice.id }}</code></td>
          <td>{{ voice.name }}</td>
          <td>{{ voice.gender || '-' }}</td>
        </tr>
      </tbody>
    </table>
  </div>
  <div v-else class="voices-note">
    <p><em>Voices are fetched dynamically via API. Use <code>tts.list_voices()</code> to get available voices.</em></p>
  </div>
</template>

<style scoped>
.voices table {
  width: 100%;
}
.voices-note {
  color: var(--vp-c-text-2);
}
</style>
