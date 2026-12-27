<!--
  Copyright (C) 2026 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("settings.title") }}</h2>
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <p class="description">{{ $t("settings.description") }}</p>
      </cv-column>
    </cv-row>
    <cv-row v-if="error.getConfiguration">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.get-configuration')"
          :description="error.getConfiguration"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row v-if="error.getStatus">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.get-status')"
          :description="error.getStatus"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <cv-form
          @submit.prevent="configureModule"
          @mousedown.capture="markPointerPress"
          @focusin="keepFocusClear"
          :class="[
            'settings-form',
            {
              'save-failed': error.configureModule || error.checkConfiguration,
            },
          ]"
        >
          <cv-tile light class="settings-section">
            <div class="section-intro">
              <h3>{{ $t("settings.web_access") }}</h3>
              <p>{{ $t("settings.web_access_description") }}</p>
            </div>
            <div class="section-body">
              <NsTextInput
                :label="$t('settings.launcher_fqdn')"
                placeholder="home.example.org"
                v-model.trim="host"
                class="mg-bottom maxwidth"
                :invalid-message="error.host"
                :disabled="
                  loading.getConfiguration ||
                  loading.checkConfiguration ||
                  loading.configureModule
                "
                ref="host"
              />
              <NsToggle
                value="letsEncrypt"
                :label="$t('settings.lets_encrypt')"
                v-model="isLetsEncryptEnabled"
                :disabled="stillLoading"
                class="mg-bottom"
              >
                <template #tooltip>
                  <div class="mg-bottom-sm">
                    {{ $t("settings.lets_encrypt_tips") }}
                  </div>
                  <div class="mg-bottom-sm">
                    <cv-link @click="goToCertificates">
                      {{ $t("settings.go_to_tls_certificates") }}
                    </cv-link>
                  </div>
                </template>
                <template slot="text-left">{{
                  $t("settings.disabled")
                }}</template>
                <template slot="text-right">{{
                  $t("settings.enabled")
                }}</template>
              </NsToggle>
              <NsInlineNotification
                v-if="isLetsEncryptCurrentlyEnabled && !isLetsEncryptEnabled"
                kind="warning"
                :title="$t('settings.lets_encrypt_disabled_title')"
                :description="
                  $t('settings.lets_encrypt_disabled_description', {
                    node: status.node_ui_name || status.node,
                  })
                "
                :showCloseButton="false"
              />
              <div v-if="validationErrorDetails.length" ref="certificateError">
                <NsInlineNotification
                  kind="error"
                  :title="$t('settings.cannot_obtain_certificate')"
                  :showCloseButton="false"
                >
                  <template #description>
                    <div class="flex flex-col gap-2">
                      <div
                        v-for="(detail, index) in validationErrorDetails"
                        :key="index"
                      >
                        {{ detail }}
                      </div>
                    </div>
                  </template>
                </NsInlineNotification>
              </div>
            </div>
          </cv-tile>
          <cv-tile light class="settings-section">
            <div class="section-intro">
              <h3>{{ $t("settings.login") }}</h3>
              <p>{{ $t("settings.login_description") }}</p>
            </div>
            <div class="section-body">
              <cv-radio-group
                :legend="$t('settings.auth_mode')"
                vertical
                class="mg-bottom"
              >
                <cv-radio-button
                  v-model="authMode"
                  name="auth_mode"
                  value="public"
                  :label="$t('settings.auth_mode_public')"
                  :disabled="stillLoading"
                />
                <cv-radio-button
                  v-model="authMode"
                  name="auth_mode"
                  value="ldap"
                  :label="$t('settings.auth_mode_ldap')"
                  :disabled="stillLoading"
                />
              </cv-radio-group>
              <NsInlineNotification
                v-if="notice === 'public'"
                kind="warning"
                :title="$t('settings.public_warning_title')"
                :description="publicWarning"
                :showCloseButton="false"
              />
              <template v-if="authMode === 'ldap'">
                <NsComboBox
                  v-if="ldapDomainList.length || ldapDomain"
                  v-model="ldapDomain"
                  :options="domainOptions"
                  :title="$t('settings.ldap_domain')"
                  :label="$t('settings.choose_ldap_domain')"
                  :invalid-message="domainError"
                  :helper-text="$t('settings.ldap_domain_helper')"
                  :disabled="stillLoading"
                  auto-filter
                  auto-highlight
                  class="mg-bottom maxwidth"
                  ref="ldap_domain"
                />
                <NsInlineNotification
                  v-if="noUserDomain"
                  kind="info"
                  :title="$t('settings.no_user_domain_title')"
                  :description="$t('settings.no_user_domain_description')"
                  :actionLabel="$t('status.go_to_domains')"
                  @action="goToDomains"
                  :showCloseButton="false"
                />
                <NsInlineNotification
                  v-if="notice === 'login_on'"
                  kind="warning"
                  :title="$t('settings.login_on_title')"
                  :description="$t('settings.login_on_description')"
                  :showCloseButton="false"
                />
                <NsInlineNotification
                  v-if="notice === 'domain_change'"
                  kind="warning"
                  :title="$t('settings.domain_change_title')"
                  :description="domainChangeWarning"
                  :showCloseButton="false"
                />
              </template>
            </div>
          </cv-tile>
          <cv-tile
            v-if="authMode === 'ldap' && ldapDomainList.length"
            light
            class="settings-section"
          >
            <div class="section-intro">
              <h3>{{ $t("settings.password_change") }}</h3>
              <p>{{ $t("settings.password_change_description") }}</p>
            </div>
            <div class="section-body">
              <NsToggle
                value="passwordPortal"
                :label="$t('settings.password_portal')"
                v-model="isPasswordPortalEnabled"
                :disabled="stillLoading"
                class="mg-bottom"
              >
                <template #tooltip>
                  {{ $t("settings.password_portal_tips") }}
                </template>
                <template slot="text-left">{{
                  $t("settings.disabled")
                }}</template>
                <template slot="text-right">{{
                  $t("settings.enabled")
                }}</template>
              </NsToggle>
              <NsTextInput
                v-if="isPasswordPortalEnabled"
                v-model.trim="passwordPortalUrl"
                :label="$t('settings.password_portal_url')"
                placeholder="https://node.example.org/users-admin/example.org/"
                :helper-text="passwordPortalHelper"
                :invalid-message="error.password_portal_url"
                :disabled="stillLoading || loading.suggestPasswordPortal"
                class="maxwidth"
                ref="password_portal_url"
              />
            </div>
          </cv-tile>
          <!-- Sticky stops at its parent: keep the bar a child of the form -->
          <div ref="saveBar" class="save-bar">
            <NsInlineNotification
              v-if="error.configureModule"
              kind="error"
              :title="$t('action.configure-module')"
              :description="error.configureModule"
              :showCloseButton="false"
              class="save-error"
            />
            <NsInlineNotification
              v-if="error.checkConfiguration"
              kind="error"
              :title="$t('action.get-configuration')"
              :description="error.checkConfiguration"
              :showCloseButton="false"
              class="save-error"
            />
            <NsButton
              ref="save"
              kind="primary"
              :icon="Save20"
              :loading="loading.checkConfiguration || loading.configureModule"
              :disabled="saveDisabled"
              >{{ $t("settings.save") }}</NsButton
            >
          </div>
        </cv-form>
      </cv-column>
    </cv-row>
    <NsModal
      kind="danger"
      :visible="isConfirmingPublic"
      @modal-hidden="cancelPublic"
      @primary-click="confirmPublic"
    >
      <template slot="title">{{
        $t("settings.confirm_public_title")
      }}</template>
      <template slot="content">
        <!-- Takes the focus: on the main button a second Enter would confirm -->
        <div tabindex="0" data-modal-primary-focus>
          <p class="mg-bottom">{{ $t("settings.public_warning_title") }}</p>
          <p>{{ publicWarning }}</p>
        </div>
      </template>
      <template slot="secondary-button">{{ $t("common.cancel") }}</template>
      <template slot="primary-button">{{
        $t("settings.confirm_public")
      }}</template>
    </NsModal>
  </cv-grid>
</template>

<script>
import { mapState } from "vuex";
import {
  QueryParamService,
  UtilService,
  TaskService,
  IconService,
  PageTitleService,
} from "@nethserver/ns8-ui-lib";
import ModuleTask from "@/mixins/moduleTask";
import { countRestricted } from "@/launcherHealth";
import {
  isDomainMissing,
  loginNotice,
  needsConfirmation,
} from "@/settingsRules";

export default {
  name: "Settings",
  mixins: [
    TaskService,
    IconService,
    UtilService,
    QueryParamService,
    PageTitleService,
    ModuleTask,
  ],
  pageTitle() {
    return this.$t("settings.title") + " - " + this.appName;
  },
  data() {
    return {
      q: {
        page: "settings",
      },
      status: {},
      validationErrorDetails: [],
      urlCheckInterval: null,
      host: "",
      isLetsEncryptEnabled: false,
      isLetsEncryptCurrentlyEnabled: false,
      authMode: "public",
      ldapDomain: "",
      ldapDomainList: [],
      isPasswordPortalEnabled: false,
      passwordPortalUrl: "",
      passwordPortalHelper: "",
      // What is stored on the node, apart from the form
      saved: { host: "", authMode: "public", domain: "" },
      savedPortalUrl: "",
      // null until get-settings answers, and after its failure
      restrictedCount: null,
      isConfigurationRead: false,
      isConfirmingPublic: false,
      loading: {
        getConfiguration: false,
        checkConfiguration: false,
        configureModule: false,
        getStatus: false,
        suggestPasswordPortal: false,
      },
      suggestToken: 0,
      error: {
        getConfiguration: "",
        checkConfiguration: "",
        configureModule: "",
        host: "",
        lets_encrypt: "",
        auth_mode: "",
        ldap_domain: "",
        password_portal_url: "",
        getStatus: "",
      },
    };
  },
  watch: {
    isPasswordPortalEnabled(enabled) {
      if (enabled && !this.passwordPortalUrl) {
        this.fillPasswordPortal();
      }
    },
    ldapDomain() {
      // Drop any suggestion still running for the previous domain
      this.suggestToken++;
      this.loading.suggestPasswordPortal = false;
      // A portal URL belongs to one domain
      this.passwordPortalUrl = "";
      this.passwordPortalHelper = "";
      if (this.isPasswordPortalEnabled) {
        this.fillPasswordPortal();
      }
    },
  },
  computed: {
    ...mapState(["instanceName", "core", "appName"]),
    domainOptions() {
      return this.ldapDomainList.map((domain) => ({
        name: domain,
        label: domain,
        value: domain,
      }));
    },
    stillLoading() {
      return (
        this.loading.getConfiguration ||
        this.loading.checkConfiguration ||
        this.loading.configureModule ||
        this.loading.getStatus
      );
    },
    form() {
      return { authMode: this.authMode, domain: this.ldapDomain };
    },
    notice() {
      return loginNotice(this.saved, this.form);
    },
    // Not kept in "error", which clearErrors empties
    domainError() {
      return this.isConfigurationRead &&
        isDomainMissing(this.form, this.ldapDomainList)
        ? this.$t("settings.user_domain_not_found")
        : this.error.ldap_domain;
    },
    noUserDomain() {
      return this.isConfigurationRead && !this.ldapDomainList.length;
    },
    saveDisabled() {
      return (
        !this.isConfigurationRead ||
        this.loading.getConfiguration ||
        this.loading.checkConfiguration ||
        this.loading.configureModule ||
        this.loading.suggestPasswordPortal ||
        (this.authMode === "ldap" && this.noUserDomain)
      );
    },
    publicWarning() {
      const texts = [this.$t("settings.public_warning_description")];
      const count = this.restrictedCount;
      if (count !== null) {
        texts.unshift(
          this.$tc("settings.public_warning_restricted", count, { count })
        );
      }
      return texts.join(" ");
    },
    domainChangeWarning() {
      const domain = this.ldapDomain;
      const count = this.restrictedCount;
      const texts = [this.$t("settings.domain_change_description", { domain })];
      if (count) {
        texts.push(
          this.$tc("settings.domain_change_restricted", count, {
            count,
            domain,
          })
        );
      }
      return texts.join(" ");
    },
  },
  created() {
    this.getConfiguration();
    this.getStatus();
    this.getRestrictedCount();
  },
  beforeRouteEnter(to, from, next) {
    next((vm) => {
      vm.watchQueryData(vm);
      vm.urlCheckInterval = vm.initUrlBindingForApp(vm, vm.q.page);
    });
  },
  beforeRouteLeave(to, from, next) {
    clearInterval(this.urlCheckInterval);
    next();
  },
  methods: {
    goToCertificates() {
      this.core.$router.push("/settings/tls-certificates");
    },
    goToDomains() {
      this.core.$router.push("/domains");
    },
    // The focus of a press comes in the same task as its mouse down
    markPointerPress() {
      this.pointerPress = true;
      setTimeout(() => {
        this.pointerPress = false;
      }, 0);
    },
    // The browser takes a field under the bar as visible and does not scroll to it.
    // A press must not scroll: the page would move before the release and the click would be lost
    keepFocusClear(event) {
      const field = event.target;
      const bar = this.$refs.saveBar;
      if (this.pointerPress || !bar || bar.contains(field)) {
        return;
      }
      if (
        field.getBoundingClientRect().bottom <= bar.getBoundingClientRect().top
      ) {
        return;
      }
      // Unlike the focus itself, this honours scroll-margin-bottom
      field.scrollIntoView({ block: "nearest" });
      // A field taller than the free space keeps its top in view
      if (field.getBoundingClientRect().top < 0) {
        field.scrollIntoView({ block: "start" });
      }
    },
    // Only for the number in the warnings: a failure just leaves it out
    getRestrictedCount() {
      this.restrictedCount = null;
      const ignore = () => {};
      this.runModuleTask({
        action: "get-settings",
        data: {},
        completed: (output) => {
          this.restrictedCount = countRestricted(
            { apps: output.apps || {}, links: output.links || [] },
            output.discovered || []
          );
        },
        aborted: ignore,
        failed: ignore,
      });
    },
    // Promise form of runModuleTask, for steps that must run one after the other
    taskOutput(task) {
      return new Promise((resolve, reject) => {
        const fail = () => reject(new Error(task.action));
        this.runModuleTask({
          ...task,
          completed: resolve,
          aborted: fail,
          failed: fail,
          validationFailed: fail,
        });
      });
    },
    fillPasswordPortal() {
      if (this.ldapDomain === this.saved.domain && this.savedPortalUrl) {
        this.passwordPortalUrl = this.savedPortalUrl;
      } else {
        this.suggestPasswordPortal();
      }
    },
    // Same URL as the "User portal" link of the core domain page:
    // the FQDN of the node running the first provider of the domain
    async suggestPasswordPortal() {
      const domain = this.ldapDomain;
      if (!domain) {
        return;
      }
      const token = ++this.suggestToken;
      this.loading.suggestPasswordPortal = true;
      this.passwordPortalHelper = "";
      let url = "";
      try {
        const output = await this.taskOutput({
          target: "cluster",
          action: "list-user-domains",
        });
        const found = output.domains.find((d) => d.name === domain);
        const provider =
          found &&
          found.location === "internal" &&
          found.providers.find((p) => p.node);
        if (provider) {
          const fqdn = await this.taskOutput({
            target: "node",
            nodeId: provider.node,
            action: "get-fqdn",
          });
          url = `https://${fqdn.hostname}.${fqdn.domain}/users-admin/${domain}/`;
        }
      } catch (err) {
        console.error("cannot suggest the password portal", err);
      }
      // The admin may have picked another domain meanwhile
      if (token !== this.suggestToken) {
        return;
      }
      this.loading.suggestPasswordPortal = false;
      this.passwordPortalUrl = url;
      this.passwordPortalHelper = url
        ? this.$t("settings.password_portal_suggested")
        : this.$t("settings.password_portal_no_suggestion");
    },
    async getStatus() {
      this.loading.getStatus = true;
      this.error.getStatus = "";
      const showError = (message) => {
        this.error.getStatus = message;
        this.loading.getStatus = false;
      };
      await this.runModuleTask({
        action: "get-status",
        completed: (output) => {
          this.status = output;
          this.loading.getStatus = false;
        },
        aborted: showError,
        failed: showError,
      });
    },
    keepSaved(config) {
      this.saved = {
        host: config.host,
        authMode: config.auth_mode,
        domain: config.ldap_domain,
      };
      this.savedPortalUrl = config.password_portal_url || "";
      this.isLetsEncryptCurrentlyEnabled = config.lets_encrypt;
      this.ldapDomainList = config.ldap_domain_list;
    },
    // A failed save may have stored part of it: then read again but keep the form
    async getConfiguration({ keepForm = false } = {}) {
      this.loading.getConfiguration = true;
      this.error.getConfiguration = "";
      const showError = (message) => {
        this.error.getConfiguration = message;
        this.loading.getConfiguration = false;
        // What is stored is unknown: no save until it is read
        this.isConfigurationRead = false;
      };
      await this.runModuleTask({
        action: "get-configuration",
        completed: (config) => {
          if (keepForm) {
            this.keepSaved(config);
            this.loading.getConfiguration = false;
          } else {
            this.getConfigurationCompleted(config);
          }
        },
        aborted: showError,
        failed: showError,
      });
    },
    getConfigurationCompleted(config) {
      // Before the form: the ldapDomain watcher reads the saved values
      this.keepSaved(config);
      this.host = config.host;
      this.isLetsEncryptEnabled = config.lets_encrypt;
      this.authMode = config.auth_mode;
      this.ldapDomain = config.ldap_domain;
      this.passwordPortalUrl = this.savedPortalUrl;
      this.isPasswordPortalEnabled = !!this.passwordPortalUrl;
      this.passwordPortalHelper = "";

      this.loading.getConfiguration = false;
      this.isConfigurationRead = true;
      if (!config.host) {
        this.focusElement("host");
      }
    },
    validateConfigureModule() {
      this.clearErrors(this);
      this.validationErrorDetails = [];
      let isValidationOk = true;
      if (!this.host) {
        this.error.host = this.$t("common.required");

        if (isValidationOk) {
          this.focusElement("host");
        }
        isValidationOk = false;
      }
      if (this.authMode === "ldap" && !this.ldapDomain) {
        this.error.ldap_domain = this.$t("common.required");
        if (isValidationOk) {
          this.focusElement("ldap_domain");
        }
        isValidationOk = false;
      }
      if (isDomainMissing(this.form, this.ldapDomainList)) {
        if (isValidationOk) {
          this.focusElement("ldap_domain");
        }
        isValidationOk = false;
      }
      if (this.authMode === "ldap" && this.isPasswordPortalEnabled) {
        if (!this.passwordPortalUrl) {
          this.error.password_portal_url = this.$t("common.required");
        } else if (!/^https:\/\/\S+$/.test(this.passwordPortalUrl)) {
          this.error.password_portal_url = this.$t(
            "settings.password_portal_url_pattern"
          );
        }
        if (this.error.password_portal_url) {
          if (isValidationOk) {
            this.focusElement("password_portal_url");
          }
          isValidationOk = false;
        }
      }
      return isValidationOk;
    },
    configureModuleValidationFailed(validationErrors) {
      this.loading.configureModule = false;
      let focusAlreadySet = false;
      for (const validationError of validationErrors) {
        const param = validationError.parameter;
        if (validationError.details) {
          // show inline error notification with details
          this.validationErrorDetails = validationError.details
            .split("\n")
            .filter((detail) => detail.trim() !== "");
          // No field to focus, and the user is at the Save button
          this.$nextTick(() => {
            const notification = this.$refs.certificateError;
            if (notification) {
              notification.scrollIntoView({ block: "nearest" });
            }
          });
        } else {
          // set i18n error message
          this.error[param] = this.$t("settings." + validationError.error);
          if (!focusAlreadySet) {
            this.focusElement(param);
            focusAlreadySet = true;
          }
        }
      }
    },
    // Also reached with Enter in a field, whatever the state of the button
    async configureModule() {
      if (this.isConfirmingPublic || this.saveDisabled) {
        return;
      }
      if (!this.validateConfigureModule()) {
        return;
      }
      if (this.authMode !== "ldap" && !(await this.readSavedAgain())) {
        return;
      }
      if (needsConfirmation(this.saved, this.form)) {
        this.isConfirmingPublic = true;
        return;
      }
      this.saveConfiguration();
    },
    // The login may have been turned on since the page was opened
    async readSavedAgain() {
      this.loading.checkConfiguration = true;
      const wasLdap = this.saved.authMode === "ldap";
      try {
        this.keepSaved(await this.taskOutput({ action: "get-configuration" }));
      } catch (err) {
        console.error("cannot read the configuration before the save", err);
        this.error.checkConfiguration = this.$t(
          "settings.configuration_not_read"
        );
        return false;
      } finally {
        this.loading.checkConfiguration = false;
      }
      // The number in the warning dates from before the login
      if (!wasLdap && this.saved.authMode === "ldap") {
        this.getRestrictedCount();
      }
      return true;
    },
    cancelPublic() {
      this.isConfirmingPublic = false;
      this.$nextTick(() => this.$refs.save.$el.focus());
    },
    confirmPublic() {
      // A double click must start one task only
      if (!this.isConfirmingPublic) {
        return;
      }
      this.isConfirmingPublic = false;
      this.saveConfiguration();
    },
    async saveConfiguration() {
      this.loading.configureModule = true;
      // The node may have stored the settings even when the task was not created
      const showError = (message) => {
        this.error.configureModule = message;
        this.loading.configureModule = false;
        this.getConfiguration({ keepForm: true });
      };
      await this.runModuleTask({
        action: "configure-module",
        data: {
          host: this.host,
          lets_encrypt: this.isLetsEncryptEnabled,
          auth_mode: this.authMode,
          ldap_domain: this.authMode === "ldap" ? this.ldapDomain : "",
          password_portal_url:
            this.authMode === "ldap" && this.isPasswordPortalEnabled
              ? this.passwordPortalUrl
              : "",
        },
        title: this.$t("settings.instance_configuration", {
          instance: this.instanceName,
        }),
        description: this.$t("settings.configuring"),
        isNotificationHidden: false,
        completed: this.configureModuleCompleted,
        aborted: showError,
        failed: showError,
        validationFailed: this.configureModuleValidationFailed,
      });
    },
    configureModuleCompleted() {
      this.loading.configureModule = false;

      // reload configuration
      this.getConfiguration();
      this.getRestrictedCount();
    },
  },
};
</script>

<style scoped lang="scss">
@import "../styles/carbon-utils";
.mg-bottom {
  margin-bottom: $spacing-06;
}

.maxwidth {
  max-width: 38rem;
}

.description {
  margin-bottom: $spacing-07;
  color: $text-02;
}

.settings-section {
  display: flex;
  flex-wrap: wrap;
  gap: $spacing-05 $spacing-09;
  margin-bottom: $spacing-07;
  padding: $spacing-07;
}

.section-intro {
  // Same width in every tile: a long title wraps instead of widening the column
  flex: 0 1 15rem;
  min-width: 0;
  overflow-wrap: break-word;
  hyphens: auto;

  h3 {
    margin-bottom: $spacing-03;
  }

  p {
    color: $text-02;
  }
}

.section-body {
  flex: 999 1 30rem;
  min-width: 0;
}

.save-bar {
  position: sticky;
  bottom: 0;
  z-index: 1;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: $spacing-05;
  padding: $spacing-05 $spacing-07;
  background-color: $ui-02;
  border-top: 1px solid $ui-03;
}

.save-bar .save-error {
  flex: 1 1 20rem;
  max-width: none;
  // The notification style has a bottom margin of its own
  margin: 0;
}

// Carbon gives a notification 18rem at least: too wide for a phone
.settings-form ::v-deep .bx--inline-notification {
  min-width: 0;
}

// Without it the browser sees a field under the bar as visible and does not scroll
.settings-form ::v-deep * {
  scroll-margin-bottom: 10rem;
}

// The bar is higher on a phone while the error shows
.settings-form.save-failed ::v-deep * {
  scroll-margin-bottom: 17rem;
}

.settings-form .save-bar ::v-deep * {
  scroll-margin-bottom: 0;
}

@media (max-width: 41.98rem) {
  .settings-section,
  .save-bar {
    padding: $spacing-05;
  }
}
</style>
