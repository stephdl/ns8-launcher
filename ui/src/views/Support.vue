<!--
  Copyright (C) 2026 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("support.title") }}</h2>
      </cv-column>
    </cv-row>
    <cv-row v-if="error.getSettings">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.get-settings')"
          :description="error.getSettings"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row v-if="error.setSettings && !editing && !deleting">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.set-settings')"
          :description="error.setSettings"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <cv-tile light>
          <h4 class="mg-bottom">{{ $t("support.contacts") }}</h4>
          <cv-form class="maxwidth" @submit.prevent="saveContacts">
            <NsTextInput
              v-model.trim="contacts.url"
              :label="$t('support.url')"
              placeholder="https://support.example.org"
              :invalid-message="error.supportUrl"
              :disabled="loading.getSettings || loading.setSettings"
              maxlength="500"
              class="mg-bottom"
            />
            <NsTextInput
              v-model.trim="contacts.email"
              :label="$t('support.email')"
              placeholder="support@example.org"
              :disabled="loading.getSettings || loading.setSettings"
              maxlength="200"
              class="mg-bottom"
            />
            <NsTextInput
              v-model.trim="contacts.phone"
              :label="$t('support.phone')"
              :disabled="loading.getSettings || loading.setSettings"
              maxlength="50"
              class="mg-bottom"
            />
            <NsButton
              kind="primary"
              :icon="Save20"
              :loading="loading.setSettings"
              :disabled="saveBlocked || !!error.supportUrl"
              >{{ $t("common.save") }}</NsButton
            >
          </cv-form>
        </cv-tile>
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <cv-tile light>
          <div class="toolbar">
            <div>
              <h4>{{ $t("support.links") }}</h4>
              <p class="description">{{ $t("support.links_description") }}</p>
            </div>
            <NsButton kind="secondary" :icon="Add20" :disabled="saveBlocked" @click="editLink(-1)">{{
              $t("support.add_link")
            }}</NsButton>
          </div>
          <NsDataTable
            :allRows="linkRows"
            :columns="[
              $t('support.link_name'),
              $t('support.link_url'),
              $t('apps.column_category'),
              $t('apps.column_groups'),
            ]"
            :rawColumns="['name', 'url', 'category', 'groups']"
            :sortable="true"
            :overflow-menu="true"
            :pageSizes="[10, 25, 50]"
            :isLoading="loading.getSettings"
            :skeletonRows="3"
            :isErrorShown="!!error.getSettings"
            :errorTitle="$t('action.get-settings')"
            :errorDescription="error.getSettings"
            :itemsPerPageLabel="$t('pagination.items_per_page')"
            :rangeOfTotalItemsLabel="$t('pagination.range_of_total_items')"
            :ofTotalPagesLabel="$t('pagination.of_total_pages')"
            :backwardText="$t('pagination.previous_page')"
            :forwardText="$t('pagination.next_page')"
            :pageNumberLabel="$t('pagination.page_number')"
            @updatePage="tablePage = $event"
          >
            <template slot="empty-state">
              <NsEmptyState :title="$t('support.no_links')" />
            </template>
            <template slot="data">
              <cv-data-table-row v-for="row in tablePage" :key="row.index" :value="String(row.index)">
                <cv-data-table-cell>{{ row.name }}</cv-data-table-cell>
                <cv-data-table-cell>
                  <cv-link :href="row.url" target="_blank" rel="noopener">{{ row.url }}</cv-link>
                </cv-data-table-cell>
                <cv-data-table-cell>{{ row.category || "-" }}</cv-data-table-cell>
                <cv-data-table-cell>{{ row.groups }}</cv-data-table-cell>
                <cv-data-table-cell class="table-overflow-menu-cell">
                  <cv-overflow-menu flip-menu class="table-overflow-menu">
                    <cv-overflow-menu-item :disabled="saveBlocked" @click="editLink(row.index)">
                      <NsMenuItem :icon="Edit20" :label="$t('common.edit')" />
                    </cv-overflow-menu-item>
                    <cv-overflow-menu-item danger :disabled="saveBlocked" @click="deleteLink(row.index)">
                      <NsMenuItem :icon="TrashCan20" :label="$t('common.delete')" />
                    </cv-overflow-menu-item>
                  </cv-overflow-menu>
                </cv-data-table-cell>
              </cv-data-table-row>
            </template>
          </NsDataTable>
        </cv-tile>
      </cv-column>
    </cv-row>
    <NsModal
      size="default"
      :visible="!!editing"
      :primary-button-disabled="saveBlocked"
      @modal-hidden="closeLink"
      @primary-click="saveLink"
    >
      <template slot="title">{{
        editing && editing.index >= 0 ? $t("support.edit_link") : $t("support.add_link")
      }}</template>
      <template slot="content">
        <cv-form v-if="editing" class="modal-form" @submit.prevent="saveLink">
          <NsTextInput
            v-model.trim="editing.name"
            :label="$t('support.link_name')"
            :invalid-message="error.linkName"
            maxlength="100"
            class="mg-bottom"
          />
          <NsTextInput
            v-model.trim="editing.url"
            :label="$t('support.link_url')"
            placeholder="https://"
            :invalid-message="error.linkUrl"
            maxlength="500"
            class="mg-bottom"
          />
          <cv-select v-model="editing.category" :label="$t('apps.column_category')" class="mg-bottom">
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
            :helper-text="$t('support.groups_helper')"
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
        </cv-form>
        <NsInlineNotification
          v-if="error.getSettings"
          kind="error"
          :title="$t('action.get-settings')"
          :description="error.getSettings"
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
      :visible="!!deleting"
      :is-loading="loading.setSettings"
      :primary-button-disabled="saveBlocked"
      @modal-hidden="closeDelete"
      @primary-click="confirmDelete"
    >
      <template slot="title">{{ $t("support.delete_link") }}</template>
      <template slot="content">
        <!-- Takes the focus: on the main button a second Enter would confirm -->
        <div tabindex="0" data-modal-primary-focus>
          <p v-if="deleting" class="mg-bottom long-name">
            {{
              $t("support.delete_link_confirm", { name: deleting.link.name })
            }}
          </p>
        </div>
        <NsInlineNotification
          v-if="error.getSettings"
          kind="error"
          :title="$t('action.get-settings')"
          :description="error.getSettings"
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
import LauncherSettings from "@/mixins/LauncherSettings";
import {
  groupOptions,
  linkIndex,
  linkToStore,
  mergeContacts,
  withLink,
  withoutLink,
} from "@/supportRules";

const URL_PATTERN = /^https?:\/\/\S+$/;

export default {
  name: "Support",
  mixins: [TaskService, IconService, UtilService, QueryParamService, PageTitleService, LauncherSettings],
  pageTitle() {
    return this.$t("support.title") + " - " + this.appName;
  },
  data() {
    return {
      q: { page: "support" },
      urlCheckInterval: null,
      tablePage: [],
      editing: null,
      // The link to delete: where it was, and what it was
      deleting: null,
      authMode: "public",
      // Group names of the user domain, null until they are read
      groups: null,
      // The form has its own copy: "settings" only holds what the server has
      contacts: { url: "", email: "", phone: "" },
    };
  },
  computed: {
    ...mapState(["instanceName", "core", "appName"]),
    linkRows() {
      // The column sorts on the text the admin sees
      return this.settings.links.map((link, index) => ({
        ...link,
        groups: (link.groups || []).join(", ") || this.$t("apps.everyone"),
        index,
      }));
    },
    groupChoices() {
      const stored = this.editing ? this.editing.storedGroups : [];
      return groupOptions(this.groups, stored).map((group) => ({
        name: group,
        label: group,
        value: group,
      }));
    },
    // A save replaces the whole file: never send settings that were not read
    saveBlocked() {
      return this.loading.getSettings || this.loading.setSettings || !!this.error.getSettings;
    },
  },
  created() {
    for (const key of ["supportUrl", "linkName", "linkUrl", "listGroups"]) {
      this.$set(this.error, key, "");
    }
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
    "settings.links"(links) {
      if (!this.deleting) return;
      const index = linkIndex(links, this.deleting.index, this.deleting.link);
      if (index < 0) this.deleting = null;
      else this.deleting.index = index;
    },
    "settings.support"(stored, previous) {
      this.contacts = mergeContacts(this.contacts, previous, stored);
    },
    "contacts.url"(value) {
      this.error.supportUrl = value && !URL_PATTERN.test(value) ? this.$t("support.invalid_url") : "";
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
    // Each method checks the lock: Enter submits a form even when its button is disabled
    saveContacts() {
      if (this.saveBlocked || this.error.supportUrl) return false;
      return this.saveSettings({ support: { ...this.contacts } });
    },
    editLink(index) {
      if (this.saveBlocked) return;
      this.error.linkName = "";
      this.error.linkUrl = "";
      this.error.setSettings = "";
      const link = index >= 0 ? this.settings.links[index] : { name: "", url: "", category: "" };
      const groups = link.groups || [];
      this.editing = {
        index,
        name: link.name,
        url: link.url,
        category: link.category || "",
        groups: [...groups],
        // As at opening: a group removed by mistake stays in the options
        storedGroups: [...groups],
      };
    },
    changeGroups(groups) {
      // NsMultiSelect still answers the keyboard when disabled: a new copy shows the groups again
      this.editing.groups = this.groups === null ? [...this.editing.groups] : groups;
    },
    closeLink() {
      // A running save has not failed yet: keep its error for the page
      if (!this.loading.setSettings) this.error.setSettings = "";
      this.editing = null;
    },
    async saveLink() {
      if (this.saveBlocked) return;
      const { index, name, url } = this.editing;
      this.error.linkName = name ? "" : this.$t("common.required");
      this.error.linkUrl = URL_PATTERN.test(url) ? "" : this.$t("support.invalid_url");
      if (this.error.linkName || this.error.linkUrl) return;
      const link = linkToStore(this.editing, this.groups !== null);
      const links = withLink(this.settings.links, index, link);
      if (await this.saveSettings({ links })) this.editing = null;
    },
    deleteLink(index) {
      if (this.saveBlocked) return;
      this.error.setSettings = "";
      this.deleting = { index, link: { ...this.settings.links[index] } };
    },
    closeDelete() {
      // Also fires when the page closes the window: keep the error it must show
      if (!this.deleting) return;
      if (!this.loading.setSettings) this.error.setSettings = "";
      this.deleting = null;
    },
    async confirmDelete() {
      if (this.saveBlocked || !this.deleting) return;
      const { index: old, link } = this.deleting;
      const index = linkIndex(this.settings.links, old, link);
      if (index < 0) {
        this.deleting = null;
        return;
      }
      const links = withoutLink(this.settings.links, index);
      if (await this.saveSettings({ links })) this.deleting = null;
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
.toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: $spacing-05;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: $spacing-06;
}
.description {
  margin-top: $spacing-03;
}
.long-name {
  overflow-wrap: break-word;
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
