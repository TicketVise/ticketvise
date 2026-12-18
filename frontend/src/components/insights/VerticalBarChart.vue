<script>
import { defineComponent } from 'vue'
import { Bar } from 'vue3-chart-v2'
import nonReactiveChart from './nonReactiveChart'

export default defineComponent({
  name: 'VerticalBarChart',
  extends: Bar,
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
