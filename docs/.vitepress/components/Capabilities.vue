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
  <div v-if="caps" class="capabilities">
    <table>
      <thead>
        <tr>
          <th>Feature</th>
          <th>Value</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>Type</td>
          <td>{{ caps.type }}</td>
        </tr>
        <tr>
          <td>Streaming</td>
          <td>{{ caps.streaming ? '✓' : '-' }}</td>
        </tr>
        <tr>
          <td>Voice Cloning</td>
          <td>{{ caps.voice_cloning ? '✓' : '-' }}</td>
        </tr>
        <tr>
          <td>SSML Support</td>
          <td>{{ caps.ssml_support ? '✓' : '-' }}</td>
        </tr>
        <tr>
          <td>Speed Control</td>
          <td>{{ caps.speed_control ? `✓ (${caps.speed_range[0]}x - ${caps.speed_range[1]}x)` : '-' }}</td>
        </tr>
        <tr>
          <td>Pitch Support</td>
          <td>{{ caps.pitch_support ? '✓' : '-' }}</td>
        </tr>
        <tr>
          <td>Output Formats</td>
          <td>{{ caps.output_formats.join(', ') }}</td>
        </tr>
        <tr>
          <td>Sample Rates</td>
          <td>{{ caps.sample_rates.join(', ') }} Hz</td>
        </tr>
        <tr v-if="caps.max_text_length">
          <td>Max Text Length</td>
          <td>{{ caps.max_text_length }} chars</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.capabilities table {
  width: 100%;
}
</style>
