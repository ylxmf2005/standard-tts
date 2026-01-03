<script setup>
import adaptersData from '../data/adapters.json'

const props = defineProps({
  engine: {
    type: String,
    required: true
  }
})

const adapter = adaptersData.adapters[props.engine]
const caps = adapter?.capabilities
</script>

<template>
  <div v-if="caps" class="limitations">
    <table>
      <thead>
        <tr>
          <th>Limitation</th>
          <th>Value</th>
        </tr>
      </thead>
      <tbody>
        <tr v-if="caps.max_text_length">
          <td>Max input length</td>
          <td>{{ caps.max_text_length }} characters</td>
        </tr>
        <tr>
          <td>Voice cloning</td>
          <td>{{ caps.voice_cloning ? 'Supported' : 'Not supported' }}</td>
        </tr>
        <tr>
          <td>SSML support</td>
          <td>{{ caps.ssml_support ? 'Supported' : 'Not supported' }}</td>
        </tr>
        <tr>
          <td>Pitch control</td>
          <td>{{ caps.pitch_support ? 'Supported' : 'Not supported' }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
