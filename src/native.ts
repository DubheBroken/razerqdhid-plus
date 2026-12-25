// WebHID-compatible facade for the bundled Python worker.
export const desktop = import.meta.env.MODE === 'desktop'
export const session = { writable: false }

export async function requestNative(filters: object[]) {
  const api = (window as any).pywebview.api
  const items = await api.scan(filters, session.writable)
  return items.map((item: any, index: number) => ({
    ...item,
    collections: [{ ...item, featureReports: [{}], inputReports: [], outputReports: [] }],
    opened: false,
    async open() {
      await api.connect(index)
      this.opened = true
    },
    async close() {
      await api.disconnect()
      this.opened = false
    },
    async sendFeatureReport(id: number, data: Uint8Array) {
      if (id !== 0) throw Error('Invalid report ID')
      try {
        await api.send(Array.from(data))
      } catch (error) {
        window.dispatchEvent(new CustomEvent('hid-error', {detail: String(error)}))
        throw error
      }
    },
    async receiveFeatureReport() {
      return new DataView(Uint8Array.from(await api.receive()).buffer)
    }
  }))
}
