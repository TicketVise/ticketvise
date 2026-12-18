<script>
import { defineComponent } from 'vue'
import { Line } from 'vue3-chart-v2'
import nonReactiveChart from './nonReactiveChart'

export default defineComponent({
  name: 'LineChart',
  extends: Line,
  mixins: [nonReactiveChart],
  props: {
    data: {
      type: Object,
      default: null
    },
    options: {
      type: Object,
      default: null
    }
  },
  mounted () {
    this.renderChart(this.data, this.options)
  }
})
</script>
