import { loadQuartzConfig, loadQuartzLayout } from "./quartz/plugins/loader/config-loader"
import { Personnalisation, hebergerBibliotheques } from "./personnalisation"

const config = await loadQuartzConfig()
config.plugins.transformers.push(Personnalisation()) // en dernier : après liens et sommaire
export default config
export const layout = await loadQuartzLayout()
hebergerBibliotheques(layout)
