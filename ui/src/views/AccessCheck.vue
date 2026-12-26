<!--
  Copyright (C) 2026 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("access.title") }}</h2>
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <p class="description mg-bottom">{{ $t("access.description") }}</p>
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
    <cv-row v-if="pageState === 'domain_missing'">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('status.warning_domain_missing_title')"
          :description="$t('status.warning_domain_missing_description')"
          :actionLabel="$t('status.go_to_settings')"
          @action="goToAppPage(instanceName, 'settings')"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row v-if="checkError">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="checkError.title"
          :description="checkError.description"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row
      v-if="
        ['loading', 'not_configured', 'public', 'ready'].includes(pageState)
      "
    >
      <cv-column>
        <cv-tile light>
          <cv-skeleton-text
            v-if="pageState === 'loading'"
            :paragraph="true"
            :line-count="4"
          ></cv-skeleton-text>
          <NsEmptyState
            v-else-if="pageState === 'not_configured'"
            :title="$t('access.not_configured_title')"
          >
            <template #description>
              <p class="mg-bottom">
                {{ $t("access.not_configured_description") }}
              </p>
              <NsButton
                kind="ghost"
                :icon="ArrowRight20"
                @click="goToAppPage(instanceName, 'settings')"
                >{{ $t("status.go_to_settings") }}</NsButton
              >
            </template>
          </NsEmptyState>
          <NsEmptyState
            v-else-if="pageState === 'public'"
            :title="$t('access.public_title')"
          >
            <template #description>{{
              $t("access.public_description")
            }}</template>
          </NsEmptyState>
          <template v-else>
            <cv-form class="inline-form mg-bottom" @submit.prevent="check">
              <NsTextInput
                v-model.trim="userName"
                ref="userName"
                :label="$t('access.user')"
                :helper-text="$t('access.user_helper')"
                :invalid-message="error.userName"
                :disabled="isChecking"
              />
              <NsButton
                kind="primary"
                :icon="Search20"
                :loading="isChecking"
                :disabled="isChecking"
                >{{ $t("access.check") }}</NsButton
              >
            </cv-form>
            <NsInlineNotification
              v-if="isLocked"
              kind="warning"
              :title="$t('access.locked_title')"
              :description="$t('access.locked_description')"
              :actionLabel="$t('status.go_to_domains')"
              @action="goToDomains"
              :showCloseButton="false"
            />
            <template v-if="result">
              <h4 class="mg-bottom">{{ result.name }}</h4>
              <p class="mg-bottom">{{ $t("access.user_groups") }}</p>
              <div class="tags mg-bottom">
                <NsTag
                  v-for="group in result.groups"
                  :key="group"
                  kind="high-contrast"
                  :label="group"
                />
                <span v-if="!result.groups.length">{{
                  $t("access.no_groups")
                }}</span>
              </div>
              <NsEmptyState
                v-if="!result.rows.length"
                :title="$t('apps.no_apps')"
              />
              <p v-else class="mg-bottom">
                {{
                  $t("access.summary", {
                    visible: visibleCount,
                    total: result.rows.length,
                  })
                }}
              </p>
            </template>
            <NsDataTable
              v-if="isChecking || (result && result.rows.length)"
              :allRows="rows"
              :columns="i18nTableColumns"
              :rawColumns="tableColumns"
              :pageSizes="[10, 25, 50, 100]"
              :overflow-menu="false"
              :isLoading="isChecking"
              :skeletonRows="5"
              :itemsPerPageLabel="$t('pagination.items_per_page')"
              :rangeOfTotalItemsLabel="$t('pagination.range_of_total_items')"
              :ofTotalPagesLabel="$t('pagination.of_total_pages')"
              :backwardText="$t('pagination.previous_page')"
              :forwardText="$t('pagination.next_page')"
              :pageNumberLabel="$t('pagination.page_number')"
              @updatePage="tablePage = $event"
            >
              <template slot="data">
                <cv-data-table-row
                  v-for="row in tablePage"
                  :key="row.id"
                  :value="String(row.id)"
                >
                  <cv-data-table-cell>
                    <span class="name">{{ row.name }}</span>
                    <NsTag
                      v-if="row.external"
                      kind="blue"
                      size="sm"
                      :label="$t('access.link')"
                    />
                  </cv-data-table-cell>
                  <cv-data-table-cell>{{ row.host }}</cv-data-table-cell>
                  <cv-data-table-cell>
                    <NsTag
                      :kind="row.visible ? 'green' : 'gray'"
                      size="sm"
                      :label="
                        row.visible
                          ? $t('access.visible')
                          : $t('access.not_visible')
                      "
                    />
                  </cv-data-table-cell>
                  <cv-data-table-cell>{{
                    $t("access.reason_" + row.reason, {
                      groups: row.groups.join(", "),
                    })
                  }}</cv-data-table-cell>
                </cv-data-table-row>
              </template>
            </NsDataTable>
          </template>
        </cv-tile>
      </cv-column>
    </cv-row>
  </cv-grid>
</template>

<script>
import { mapState } from "vuex";
import {
  QueryParamService,
  TaskService,
  IconService,
  UtilService,
  PageTitleService,
} from "@nethserver/ns8-ui-lib";
import ModuleTask from "@/mixins/moduleTask";
import { isDomainMissing } from "@/settingsRules";
import { accessRows } from "@/accessCheck";

// The core sets no time limit, and a late answer could belong to another user
const CHECK_WAIT_MS = 15000;

export default {
  name: "AccessCheck",
  mixins: [
    TaskService,
    QueryParamService,
    IconService,
    UtilService,
    PageTitleService,
    ModuleTask,
  ],
  pageTitle() {
    return this.$t("access.title") + " - " + this.appName;
  },
  data() {
    return {
      q: { page: "access-check" },
      urlCheckInterval: null,
      configuration: null,
      userName: "",
      // Answers and timers with an older number are dropped
      checkNumber: 0,
      checkTimeout: 0,
      isChecking: false,
      checkError: null,
      isLocked: false,
      result: null,
      tableColumns: ["name", "host", "result", "reason"],
      tablePage: [],
      error: { getConfiguration: "", userName: "" },
    };
  },
  computed: {
    ...mapState(["instanceName", "core", "appName"]),
    pageState() {
      if (!this.configuration) {
        return this.error.getConfiguration ? "error" : "loading";
      }
      const { host, authMode, domain, domainList } = this.configuration;
      if (!host) {
        return "not_configured";
      }
      if (authMode !== "ldap") {
        return "public";
      }
      return isDomainMissing({ authMode, domain }, domainList)
        ? "domain_missing"
        : "ready";
    },
    i18nTableColumns() {
      return this.tableColumns.map((column) =>
        this.$t("access.column_" + column)
      );
    },
    rows() {
      return this.result
        ? this.result.rows.map((row, id) => ({ ...row, id }))
        : [];
    },
    visibleCount() {
      return this.rows.filter((row) => row.visible).length;
    },
  },
  created() {
    this.getConfiguration();
  },
  beforeRouteEnter(to, from, next) {
    next((vm) => {
      vm.watchQueryData(vm);
      vm.urlCheckInterval = vm.initUrlBindingForApp(vm, vm.q.page);
    });
  },
  beforeRouteLeave(to, from, next) {
    clearInterval(this.urlCheckInterval);
    this.endCheck();
    next();
  },
  beforeDestroy() {
    this.endCheck();
  },
  methods: {
    goToDomains() {
      this.core.$router.push("/domains");
    },
    async getConfiguration() {
      const showError = (message) => (this.error.getConfiguration = message);
      await this.runModuleTask({
        action: "get-configuration",
        completed: (output) => {
          this.configuration = {
            host: output.host,
            authMode: output.auth_mode,
            domain: output.ldap_domain,
            domainList: output.ldap_domain_list,
          };
        },
        aborted: showError,
        failed: showError,
      });
    },
    endCheck() {
      this.checkNumber++;
      clearTimeout(this.checkTimeout);
      this.isChecking = false;
    },
    check() {
      // Enter in the field submits even while a check runs
      if (this.isChecking) {
        return;
      }
      this.checkError = null;
      this.isLocked = false;
      this.result = null;
      this.tablePage = [];
      this.error.userName = "";
      if (!this.userName) {
        this.error.userName = this.$t("common.required");
        this.focusElement("userName");
        return;
      }
      this.isChecking = true;
      const run = {
        number: ++this.checkNumber,
        user: null,
        settings: null,
      };
      this.checkTimeout = setTimeout(() => {
        if (run.user) {
          this.failCheck(
            run,
            this.$t("action.get-settings"),
            this.$t("error.network_timeout")
          );
        } else {
          this.failCheck(run, this.$t("status.warning_domain_down_title"));
        }
      }, CHECK_WAIT_MS);
      this.readSettings(run);
      this.readUser(run, this.userName, true);
    },
    isCurrent(run) {
      return run.number === this.checkNumber;
    },
    failCheck(run, title, description = "") {
      if (this.isCurrent(run)) {
        this.endCheck();
        this.checkError = { title, description };
      }
    },
    async readSettings(run) {
      const showError = (message) =>
        this.failCheck(run, this.$t("action.get-settings"), message);
      await this.runModuleTask({
        action: "get-settings",
        data: {},
        completed: (output) => {
          run.settings = output;
          this.showResult(run);
        },
        aborted: showError,
        failed: showError,
      });
    },
    async readUser(run, name, mayAskAgain) {
      await this.runModuleTask({
        target: "cluster",
        action: "get-domain-user",
        data: { domain: this.configuration.domain, user: name },
        completed: ({ user }) => {
          if (!this.isCurrent(run)) {
            return;
          }
          // OpenLDAP finds the groups with the typed name, and it is case sensitive
          if (mayAskAgain && user.user !== name) {
            this.readUser(run, user.user, false);
            return;
          }
          if (user.locked) {
            this.endCheck();
            this.isLocked = true;
            return;
          }
          run.user = user;
          this.showResult(run);
        },
        aborted: () =>
          this.failCheck(run, this.$t("status.warning_domain_down_title")),
        failed: (message) =>
          this.failCheck(run, this.$t("action.get-domain-user"), message),
        validationFailed: (errors) => {
          if (!this.isCurrent(run)) {
            return;
          }
          if (errors.some((e) => e.error === "user_not_found")) {
            this.endCheck();
            this.error.userName = this.$t("access.user_not_found", {
              domain: this.configuration.domain,
            });
          } else {
            this.failCheck(run, this.$t("error.validation_error"));
          }
        },
      });
    },
    // Nothing shows before both answers are there
    showResult(run) {
      if (!this.isCurrent(run) || !run.user || !run.settings) {
        return;
      }
      this.endCheck();
      const { user, display_name, groups } = run.user;
      const groupNames = groups.map((g) => g.group);
      const { apps, links, discovered } = run.settings;
      this.result = {
        name: display_name ? `${display_name} (${user})` : user,
        groups: groupNames,
        rows: accessRows(
          this.configuration.authMode,
          groupNames,
          { apps: apps || {}, links: links || [] },
          discovered || []
        ),
      };
    },
  },
};
</script>

<style scoped lang="scss">
@import "../styles/carbon-utils";
.mg-bottom {
  margin-bottom: $spacing-06;
}
.description {
  max-width: 48rem;
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: $spacing-02;
}
.name {
  margin-right: $spacing-03;
}
.inline-form {
  display: flex;
  flex-wrap: wrap;
  gap: $spacing-05;
  align-items: flex-start;
  max-width: 38rem;
}
// NsTextInput keeps a bottom margin, and the button lines up with the field
.inline-form .bx--form-item {
  flex: 1;
  margin-bottom: 0;
}
// Height of the label above the field
.inline-form .bx--btn {
  margin-top: $spacing-06;
}
</style>
