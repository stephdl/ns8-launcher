<!--
  Copyright (C) 2026 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("apps.title") }}</h2>
      </cv-column>
    </cv-row>
    <cv-row v-if="error.getSettings || error.setSettings || error.refresh">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('error.error')"
          :description="notReadMessage || error.setSettings || error.refresh"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <cv-tile light>
          <div class="toolbar">
            <p class="description">{{ $t("apps.description") }}</p>
            <NsButton
              kind="secondary"
              :icon="Renew20"
              :loading="loading.refresh"
              :disabled="loading.refresh || loading.getSettings"
              @click="refreshApps"
              >{{ $t("apps.refresh") }}</NsButton
            >
          </div>
          <NsDataTable
            :allRows="rows"
            :columns="i18nTableColumns"
            :rawColumns="tableColumns"
            :sortable="true"
            :overflow-menu="true"
            :pageSizes="[10, 25, 50, 100]"
            isSearchable
            :searchPlaceholder="$t('apps.search')"
            :searchClearLabel="$t('common.clear_search')"
            :noSearchResultsLabel="$t('common.no_search_results')"
            :noSearchResultsDescription="$t('common.no_search_results_description')"
            :isLoading="loading.getSettings"
            :skeletonRows="5"
            :isErrorShown="!!error.getSettings"
            :errorTitle="error.getSettings"
            :itemsPerPageLabel="$t('pagination.items_per_page')"
            :rangeOfTotalItemsLabel="$t('pagination.range_of_total_items')"
            :ofTotalPagesLabel="$t('pagination.of_total_pages')"
            :backwardText="$t('pagination.previous_page')"
            :forwardText="$t('pagination.next_page')"
            :pageNumberLabel="$t('pagination.page_number')"
            @updatePage="tablePage = $event"
          >
            <template slot="empty-state">
              <NsEmptyState :title="$t('apps.no_apps')">
                <template #description>{{ $t("apps.no_apps_description") }}</template>
              </NsEmptyState>
            </template>
            <template slot="data">
              <cv-data-table-row
                v-for="row in tablePage"
                :key="row.id"
                :value="row.id"
              >
                <cv-data-table-cell>
                  <span :class="{ hidden: row.hidden }">{{ row.name }}</span>
                  <NsTag v-if="row.hidden" kind="gray" size="sm" :label="$t('apps.hidden')" />
                </cv-data-table-cell>
                <cv-data-table-cell>
                  <cv-link :href="row.url" target="_blank" rel="noopener">{{ row.host }}</cv-link>
                </cv-data-table-cell>
                <cv-data-table-cell>{{ row.category || "-" }}</cv-data-table-cell>
                <cv-data-table-cell>{{ row.groups.join(", ") || $t("apps.everyone") }}</cv-data-table-cell>
                <cv-data-table-cell class="table-overflow-menu-cell">
                  <cv-overflow-menu flip-menu class="table-overflow-menu">
                    <cv-overflow-menu-item
                      :disabled="saveBlocked"
                      @click="editApp(row)"
                    >
                      <NsMenuItem :icon="Edit20" :label="$t('common.edit')" />
                    </cv-overflow-menu-item>
                    <cv-overflow-menu-item
                      :disabled="saveBlocked"
                      @click="toggleHidden(row)"
                    >
                      <NsMenuItem
                        :icon="row.hidden ? View20 : ViewOff20"
                        :label="row.hidden ? $t('apps.show') : $t('apps.hide')"
                      />
                    </cv-overflow-menu-item>
                  </cv-overflow-menu>
                </cv-data-table-cell>
              </cv-data-table-row>
            </template>
          </NsDataTable>
        </cv-tile>
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <cv-tile light>
          <h4 class="mg-bottom">{{ $t("apps.categories") }}</h4>
          <p class="description mg-bottom">{{ $t("apps.categories_description") }}</p>
          <div class="tags mg-bottom">
            <cv-tag
              v-for="category in settings.categories"
              :key="category"
              kind="high-contrast"
              :label="category"
              filter
              :clear-aria-label="$t('common.delete')"
              :disabled="saveBlocked"
              @remove="removeCategory(category)"
            />
          </div>
          <cv-form class="inline-form" @submit.prevent="addCategory">
            <NsTextInput
              v-model.trim="newCategory"
              :label="$t('apps.new_category')"
              maxlength="50"
              :invalid-message="error.newCategory"
              :disabled="saveBlocked"
            />
            <NsButton kind="secondary" :icon="Add20" :disabled="!newCategory || saveBlocked">{{
              $t("apps.add_category")
            }}</NsButton>
          </cv-form>
        </cv-tile>
      </cv-column>
    </cv-row>
    <NsModal
      size="default"
      :visible="!!editing"
      :primary-button-disabled="saveBlocked"
      @modal-hidden="editing = null"
      @primary-click="saveApp"
    >
      <template slot="title">{{ $t("apps.edit_app", { host: editing && editing.host }) }}</template>
      <template slot="content">
        <cv-form v-if="editing" class="modal-form" @submit.prevent="saveApp">
          <NsTextInput
            v-model.trim="editing.name"
            :label="$t('apps.name')"
            maxlength="100"
            :helper-text="$t('apps.name_helper', { name: editing.discoveredName })"
            :placeholder="editing.discoveredName"
            class="mg-bottom"
          />
          <cv-select v-model="editing.category" :label="$t('apps.category')" class="mg-bottom">
            <cv-select-option value="">{{ $t("apps.no_category") }}</cv-select-option>
            <cv-select-option v-for="category in settings.categories" :key="category" :value="category">{{
              category
            }}</cv-select-option>
          </cv-select>
          <!-- No v-model: changeGroups refuses a change while the field is locked -->
          <NsMultiSelect
            v-if="authMode === 'ldap'"
            :value="editing.groups"
            :options="groupChoices"
            :title="$t('apps.groups')"
            :label="$t('apps.groups_placeholder')"
            :helper-text="$t('apps.groups_helper')"
            :disabled="groups === null"
            :invalid-message="error.listGroups"
            :selected-label="$t('common.selected')"
            :unselect-aria-label="$t('common.unselect')"
            :clear-selection-aria-label="$t('common.clear_selection')"
            :clear-filter-label="$t('common.clear_filter')"
            selectionFeedback="top-after-reopen"
            filterable
            auto-filter
            auto-highlight
            marginBottomOnOpen
            class="mg-bottom"
            @change="changeGroups"
          />
          <NsToggle
            value="hidden"
            v-model="editing.hidden"
            :label="$t('apps.hide_app')"
          >
            <template slot="text-left">{{ $t("common.no") }}</template>
            <template slot="text-right">{{ $t("common.yes") }}</template>
          </NsToggle>
        </cv-form>
        <NsInlineNotification
          v-if="error.getSettings"
          kind="error"
          :title="$t('action.get-settings')"
          :description="notReadMessage"
          :showCloseButton="false"
        />
        <NsInlineNotification
          v-if="error.setSettings"
          kind="error"
          :title="$t('action.set-settings')"
          :description="error.setSettings"
          :showCloseButton="false"
        />
      </template>
      <template slot="secondary-button">{{ $t("common.cancel") }}</template>
      <template slot="primary-button">{{ $t("common.save") }}</template>
    </NsModal>
    <NsModal
      kind="danger"
      :visible="!!deletingCategory"
      :is-loading="loading.setSettings"
      :primary-button-disabled="saveBlocked"
      @modal-hidden="deletingCategory = ''"
      @primary-click="confirmRemoveCategory"
    >
      <template slot="title">{{ $t("apps.delete_category") }}</template>
      <template slot="content">
        <!-- Takes the focus: on the main button a second Enter would confirm -->
        <div tabindex="0" data-modal-primary-focus>
          <template v-if="deletingCategory">
            <p class="mg-bottom long-name">
              {{
                $t("apps.delete_category_confirm", { name: deletingCategory })
              }}
            </p>
            <p>
              {{
                $tc("apps.category_apps_count", usage.apps, {
                  count: usage.apps,
                })
              }}
            </p>
            <p class="mg-bottom">
              {{
                $tc("apps.category_links_count", usage.links, {
                  count: usage.links,
                })
              }}
            </p>
            <p v-if="usage.apps || usage.links" class="mg-bottom">
              {{ $t("apps.delete_category_effect") }}
            </p>
          </template>
        </div>
        <NsInlineNotification
          v-if="error.getSettings"
          kind="error"
          :title="$t('action.get-settings')"
          :description="notReadMessage"
          :showCloseButton="false"
        />
        <NsInlineNotification
          v-if="error.setSettings"
          kind="error"
          :title="$t('action.set-settings')"
          :description="error.setSettings"
          :showCloseButton="false"
        />
      </template>
      <template slot="secondary-button">{{ $t("common.cancel") }}</template>
      <template slot="primary-button">{{ $t("common.delete") }}</template>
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
import Renew20 from "@carbon/icons-vue/es/renew/20";
import View20 from "@carbon/icons-vue/es/view/20";
import ViewOff20 from "@carbon/icons-vue/es/view--off/20";
import LauncherSettings from "@/mixins/LauncherSettings";
import { categoryUsage, withoutCategory } from "@/categoryRules";
import { groupOptions } from "@/supportRules";
import { withOverride } from "@/appRules";

export default {
  name: "Apps",
  mixins: [TaskService, IconService, UtilService, QueryParamService, PageTitleService, LauncherSettings],
  pageTitle() {
    return this.$t("apps.title") + " - " + this.appName;
  },
  data() {
    return {
      q: { page: "apps" },
      urlCheckInterval: null,
      Renew20,
      View20,
      ViewOff20,
      tablePage: [],
      tableColumns: ["name", "host", "category", "groups"],
      editing: null,
      newCategory: "",
      deletingCategory: "",
      authMode: "public",
      // Group names of the user domain, null until they are read
      groups: null,
    };
  },
  computed: {
    ...mapState(["instanceName", "core", "appName"]),
    i18nTableColumns() {
      return this.tableColumns.map((column) => this.$t("apps.column_" + column));
    },
    rows() {
      return this.discovered.map((app) => {
        const override = this.settings.apps[app.id] || {};
        return {
          ...app,
          discoveredName: app.name,
          name: override.name || app.name,
          category: override.category || "",
          groups: override.groups || [],
          hidden: "hidden" in override ? override.hidden : !!app.default_hidden,
        };
      });
    },
    usage() {
      return categoryUsage(
        this.settings,
        this.discovered,
        this.deletingCategory
      );
    },
    notReadMessage() {
      const reason = this.error.getSettings;
      return reason ? this.$t("error.settings_not_read", { reason }) : "";
    },
    groupChoices() {
      const stored = this.editing ? this.editing.storedGroups : [];
      return groupOptions(this.groups, stored).map((group) => ({
        name: group,
        label: group,
        value: group,
      }));
    },
  },
  created() {
    this.$set(this.loading, "refresh", false);
    this.$set(this.error, "refresh", "");
    this.$set(this.error, "listGroups", "");
    this.$set(this.error, "newCategory", "");
    this.getSettings();
    this.getAuthMode();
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
  watch: {
    "settings.categories"(categories) {
      if (!categories.includes(this.deletingCategory)) {
        this.deletingCategory = "";
      }
    },
  },
  methods: {
    async getAuthMode() {
      await this.runModuleTask({
        action: "get-configuration",
        data: {},
        completed: (output) => {
          this.authMode = output.auth_mode;
          if (this.authMode === "ldap") {
            this.listGroups();
          }
        },
        aborted: () => {},
        failed: () => {},
      });
    },
    async listGroups() {
      const showError = (message) => {
        this.error.listGroups = message;
      };
      await this.runModuleTask({
        action: "list-groups",
        data: {},
        completed: (output) => {
          this.groups = output.groups.map((g) => g.group);
        },
        aborted: () => showError(this.$t("apps.cannot_list_groups")),
        failed: showError,
      });
    },
    async refreshApps() {
      this.loading.refresh = true;
      this.error.refresh = "";
      const showError = (message) => {
        this.error.refresh = message;
        this.loading.refresh = false;
      };
      await this.runModuleTask({
        action: "refresh-apps",
        data: {},
        isNotificationHidden: false,
        completed: () => {
          this.loading.refresh = false;
          this.getSettings();
        },
        aborted: showError,
        failed: showError,
      });
    },
    // Each method checks the lock: Enter submits a form even when its button is disabled
    editApp(row) {
      if (this.saveBlocked) return;
      this.error.setSettings = "";
      this.editing = {
        id: row.id,
        host: row.host,
        discoveredName: row.discoveredName,
        name: (this.settings.apps[row.id] || {}).name || "",
        category: row.category,
        groups: [...row.groups],
        // As at opening: a group removed by mistake stays in the options
        storedGroups: [...row.groups],
        hidden: row.hidden,
      };
    },
    changeGroups(groups) {
      // NsMultiSelect still answers the keyboard when disabled: a new copy shows the groups again
      this.editing.groups = this.groups === null ? [...this.editing.groups] : groups;
    },
    async saveApp() {
      if (this.saveBlocked || !this.editing) return;
      const { id, name, category, groups, hidden } = this.editing;
      const override = { name, category, hidden };
      // With no group list the key is left out, so the stored groups stay
      if (this.groups !== null) override.groups = groups;
      const apps = withOverride(
        this.settings.apps,
        this.discovered,
        id,
        override
      );
      if (await this.saveSettings({ apps })) this.editing = null;
    },
    toggleHidden(row) {
      if (this.saveBlocked) return;
      const current = this.settings.apps[row.id] || {};
      const override = { ...current, hidden: !row.hidden };
      this.saveSettings({
        apps: withOverride(
          this.settings.apps,
          this.discovered,
          row.id,
          override
        ),
      });
    },
    async addCategory() {
      if (this.saveBlocked || !this.newCategory) return;
      this.error.newCategory = "";
      if (this.settings.categories.includes(this.newCategory)) {
        this.error.newCategory = this.$t("apps.category_exists");
        return;
      }
      const categories = [...this.settings.categories, this.newCategory];
      if (await this.saveSettings({ categories })) this.newCategory = "";
    },
    removeCategory(category) {
      // cv-tag emits on Enter even when disabled
      if (this.saveBlocked) return;
      this.error.setSettings = "";
      this.deletingCategory = category;
    },
    async confirmRemoveCategory() {
      if (this.saveBlocked || !this.deletingCategory) return;
      const parts = withoutCategory(this.settings, this.deletingCategory);
      if (await this.saveSettings(parts)) this.deletingCategory = "";
    },
  },
};
</script>

<style scoped lang="scss">
@import "../styles/carbon-utils";
.mg-bottom {
  margin-bottom: $spacing-06;
}
.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: $spacing-05;
  align-items: center;
  justify-content: space-between;
  margin-bottom: $spacing-06;
}
.description {
  max-width: 48rem;
}
.long-name {
  overflow-wrap: break-word;
}
.hidden {
  opacity: 0.6;
  margin-right: $spacing-03;
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: $spacing-02;
}
.inline-form {
  display: flex;
  flex-wrap: wrap;
  gap: $spacing-05;
  align-items: flex-end;
  max-width: 38rem;
}
// NsTextInput keeps a bottom margin that pushes the button below the field
.inline-form .bx--form-item {
  flex: 1;
  margin-bottom: 0;
}
// Carbon gives dropdowns and text inputs different widths: line them up
.modal-form .bx--form-item,
.modal-form .bx--select-input__wrapper,
.modal-form .bx--select-input,
.modal-form .bx--list-box,
.modal-form .bx--text-input,
.modal-form .bx--multi-select {
  width: 100%;
  max-width: 38rem;
}
</style>
