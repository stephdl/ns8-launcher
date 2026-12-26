//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//
import ModuleTask from "@/mixins/moduleTask";

// set-settings replaces the whole page content, so every page loads the
// full settings and sends them back with its own part changed.
export default {
  mixins: [ModuleTask],
  data() {
    return {
      settings: {
        welcome: "",
        support: { url: "", email: "", phone: "" },
        categories: [],
        apps: {},
        links: [],
      },
      discovered: [],
      updated: 0,
      logoSet: false,
      loading: { getSettings: false, setSettings: false },
      error: { getSettings: "", setSettings: "" },
    };
  },
  methods: {
    async getSettings() {
      this.loading.getSettings = true;
      this.error.getSettings = "";
      const showError = (message) => {
        this.error.getSettings = message;
        this.loading.getSettings = false;
      };
      await this.runModuleTask({
        action: "get-settings",
        data: {},
        completed: (output) => {
          this.settings = {
            welcome: output.welcome || "",
            support: { url: "", email: "", phone: "", ...output.support },
            categories: output.categories || [],
            apps: output.apps || {},
            links: output.links || [],
          };
          this.discovered = output.discovered || [];
          this.updated = output.updated || 0;
          this.logoSet = output.logo_set;
          this.loading.getSettings = false;
          this.onSettingsLoaded && this.onSettingsLoaded();
        },
        aborted: showError,
        failed: showError,
      });
    },
    // Resolves once the task ends, true when the settings were saved
    async saveSettings(extra = {}) {
      // Enter in a field submits the form even while a save is running
      if (this.loading.setSettings) {
        return false;
      }
      this.loading.setSettings = true;
      this.error.setSettings = "";
      return new Promise((resolve) => {
        this.runModuleTask({
          action: "set-settings",
          data: { ...this.settings, ...extra },
          isNotificationHidden: false,
          completed: () => {
            this.loading.setSettings = false;
            this.getSettings();
            resolve(true);
          },
          aborted: (message) => {
            this.error.setSettings = message;
            this.loading.setSettings = false;
            // Drop the local edits the server did not store
            this.getSettings();
            resolve(false);
          },
          validationFailed: (validationErrors) => {
            this.loading.setSettings = false;
            // Schema errors have no message of their own
            this.error.setSettings = validationErrors
              .map((e) =>
                this.$te("settings." + e.error)
                  ? this.$t("settings." + e.error)
                  : this.$t("error.validation_error")
              )
              .join(", ");
            this.getSettings();
            resolve(false);
          },
          failed: (message) => {
            this.error.setSettings = message;
            this.loading.setSettings = false;
            resolve(false);
          },
        });
      });
    },
  },
};
