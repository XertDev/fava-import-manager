import { mount } from 'svelte'
import './app.css'
import App from './App.svelte'


function renderApp(container: HTMLElement, extensionContext: unknown) {
  mount(App, {
    target: container,
  });
}

export type FavaExtenstionContext = unknown;

export default {
  onExtensionPageLoad(extensionContext: FavaExtenstionContext) {
    const container = document.getElementById("favaDashboardsApp");
    renderApp(container!, extensionContext);
  },
};