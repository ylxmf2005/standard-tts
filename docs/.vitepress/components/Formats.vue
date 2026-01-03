<script setup>
import adaptersData from '../data/adapters.json'

const props = defineProps({
  engine: {
    type: String,
    required: true
  }
})

const adapter = adaptersData.adapters[props.engine]
const formats = adapter?.capabilities?.output_formats || []
</script>

<template>
  <div v-if="formats.length" class="formats">
    <table>
      <thead>
        <tr>
          <th>Format</th>
          <th>Extension</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="fmt in formats" :key="fmt">
          <td><code>{{ fmt }}</code></td>
          <td>.{{ fmt }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
