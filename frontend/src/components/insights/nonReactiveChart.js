import { markRaw } from 'vue'

/**
 * Mixin for the vue3-chart-v2 wrappers that keeps the Chart.js instance out of Vue's reactivity.
 *
 * vue3-chart-v2 stores the chart in reactive component data, so the chart it destroys on unmount is a Vue proxy
 * instead of the chart itself. Chart.js 2 looks up running animations by identity, so it does not stop the animation
 * of a chart closed while it was still animating. That animation then crashes on the destroyed canvas and leaves
 * Chart.js' shared animation loop broken: after that, no chart on the page renders until a reload.
 *
 * Replacing the (shallowly merged) `state` with a raw object means the chart is never wrapped in a proxy.
 */
export default {
  data () {
    return {
      state: markRaw({ chartObj: null })
    }
  }
}
