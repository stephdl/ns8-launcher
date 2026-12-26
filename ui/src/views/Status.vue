<!--
  Copyright (C) 2023 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("status.title") }}</h2>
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
    <cv-row v-if="error.listBackupRepositories">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.list-backup-repositories')"
          :description="error.listBackupRepositories"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row v-if="error.listBackups">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.list-backups')"
          :description="error.listBackups"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <div
          class="card-grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 3xl:grid-cols-4"
        >
          <NsInfoCard
            light
            :title="$t('status.launcher_webapp')"
            :description="this.host ? this.host : $t('status.not_configured')"
            :icon="Wikis32"
            :loading="loading.getConfiguration"
            :isErrorShown="!!error.getConfiguration"
            :errorTitle="$t('error.cannot_retrieve_configuration')"
            :errorDescription="error.getConfiguration"
            class="min-height-card"
          >
            <template slot="content">
              <NsButton
                v-if="this.host"
                kind="ghost"
                :icon="Launch20"
                :disabled="loading.getConfiguration"
                @click="goToWebapp"
              >
                {{ $t("status.open_webapp") }}
              </NsButton>
              <NsButton
                v-else
                kind="ghost"
                :disabled="loading.getConfiguration"
                :icon="ArrowRight20"
                @click="goToAppPage(instanceName, 'settings')"
              >
                {{ $t("status.configure") }}
              </NsButton>
            </template>
          </NsInfoCard>
          <NsInfoCard
            light
            :title="status.instance || '-'"
            :description="$t('status.app_instance')"
            :icon="Application32"
            :loading="loading.getStatus || loading.getConfiguration"
            class="min-height-card"
          >
            <template slot="content">
              <NsButton
                kind="ghost"
                :icon="Restart20"
                :disabled="
                  loading.getStatus || isWaitingForServices || !status.node
                "
                @click="isShownRestartModuleModal = true"
              >
                {{ core.$t("apps_status.restart_application") }}
              </NsButton>
            </template>
          </NsInfoCard>
          <NsInfoCard
            light
            :title="installationNodeTitle"
            :titleTooltip="installationNodeTitleTooltip"
            :description="$t('status.installation_node')"
            :icon="Chip32"
            :loading="loading.getStatus || loading.getConfiguration"
            class="min-height-card"
          >
            <template slot="content">
              <NsButton
                kind="ghost"
                :icon="ArrowRight20"
                :disabled="!status.node"
                @click="goToNodeDetails"
              >
                {{ $t("status.go_to_node_details") }}
              </NsButton>
            </template>
          </NsInfoCard>
          <NsBackupCard
            :title="core.$t('backup.title')"
            :noBackupMessage="core.$t('backup.no_backup_configured')"
            :goToBackupLabel="core.$t('backup.go_to_backup')"
            :repositoryLabel="core.$t('backup.repository')"
            :statusLabel="core.$t('common.status')"
            :statusSuccessLabel="core.$t('common.success')"
            :statusNotRunLabel="core.$t('backup.backup_has_not_run_yet')"
            :statusErrorLabel="core.$t('error.error')"
            :completedLabel="core.$t('backup.completed')"
            :durationLabel="core.$t('backup.duration')"
            :totalSizeLabel="core.$t('backup.total_size')"
            :totalFileCountLabel="core.$t('backup.total_file_count')"
            :backupDisabledLabel="core.$t('common.disabled')"
            :showMoreLabel="core.$t('common.show_more')"
            :moduleId="instanceName"
            :moduleUiName="instanceLabel"
            :repositories="backupRepositories"
            :backups="backups"
            :loading="loading.listBackupRepositories || loading.listBackups"
            :coreContext="core"
            light
          />
          <NsSystemLogsCard
            :title="core.$t('system_logs.card_title')"
            :description="
              core.$t('system_logs.card_description', {
                name: instanceLabel || instanceName,
              })
            "
            :buttonLabel="core.$t('system_logs.card_button_label')"
            :router="core.$router"
            context="module"
            :moduleId="instanceName"
            light
          />
        </div>
      </cv-column>
    </cv-row>
    <!-- services -->
    <cv-row>
      <cv-column class="page-subtitle">
        <h4>{{ $tc("status.services", 2) }}</h4>
      </cv-column>
    </cv-row>
    <cv-row
      v-if="
        !loading.getStatus && !loading.getConfiguration && !isWaitingForServices
      "
    >
      <cv-column v-if="error.getStatus || !status.services.length">
        <cv-tile light>
          <NsEmptyState :title="$t('status.no_services')"> </NsEmptyState>
        </cv-tile>
      </cv-column>
      <cv-column v-else-if="servicesList.length">
        <div
          class="card-grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 3xl:grid-cols-4"
        >
          <NsSystemdServiceCard
            v-for="service in servicesList"
            :key="service.name"
            light
            class="min-height-card"
            :serviceName="service.name"
            :active="service.active"
            :failed="service.failed"
            :enabled="service.enabled"
            :icon="Cube32"
            :failedLabel="$t('status.service_failed')"
            :activeLabel="core.$t('common.active')"
            :inactiveLabel="core.$t('common.not_active')"
            :enabledLabel="core.$t('common.enabled')"
            :disaledLabel="core.$t('common.disabled')"
          />
        </div>
      </cv-column>
      <cv-column v-else-if="error.getConfiguration">
        <cv-tile light>
          <NsEmptyState :title="$t('error.cannot_retrieve_configuration')">
          </NsEmptyState>
        </cv-tile>
      </cv-column>
      <cv-column v-else-if="!host">
        <cv-tile light>
          <NsEmptyState :title="$t('status.not_configured')"> </NsEmptyState>
        </cv-tile>
      </cv-column>
      <cv-column v-else>
        <cv-tile light>
          <NsEmptyState :title="$t('status.all_services_running')">
            <template #pictogram>
              <CircleCheckPictogram />
            </template>
          </NsEmptyState>
        </cv-tile>
      </cv-column>
    </cv-row>
    <cv-row v-else>
      <cv-column :md="4" :max="4">
        <cv-tile light>
          <cv-skeleton-text
            :paragraph="true"
            :line-count="4"
          ></cv-skeleton-text>
        </cv-tile>
      </cv-column>
    </cv-row>
    <!-- images -->
    <cv-row>
      <cv-column class="page-subtitle">
        <h4>{{ $tc("status.app_images", 2) }}</h4>
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <cv-tile light>
          <NsDataTable
            :allRows="status.images"
            :columns="i18nImageColumns"
            :rawColumns="imageColumns"
            :sortable="true"
            :pageSizes="[10, 25, 50, 100]"
            :overflow-menu="false"
            :isLoading="loading.getStatus"
            :skeletonRows="3"
            :itemsPerPageLabel="$t('pagination.items_per_page')"
            :rangeOfTotalItemsLabel="$t('pagination.range_of_total_items')"
            :ofTotalPagesLabel="$t('pagination.of_total_pages')"
            :backwardText="$t('pagination.previous_page')"
            :forwardText="$t('pagination.next_page')"
            :pageNumberLabel="$t('pagination.page_number')"
            @updatePage="imageTablePage = $event"
          >
            <template slot="empty-state">
              <NsEmptyState :title="$t('status.no_images')" />
            </template>
            <template slot="data">
              <cv-data-table-row
                v-for="row in imageTablePage"
                :key="row.name"
                :value="row.name"
              >
                <cv-data-table-cell class="break-word">{{
                  row.name
                }}</cv-data-table-cell>
                <cv-data-table-cell>{{ row.size }}</cv-data-table-cell>
                <cv-data-table-cell>{{ row.created }}</cv-data-table-cell>
              </cv-data-table-row>
            </template>
          </NsDataTable>
        </cv-tile>
      </cv-column>
    </cv-row>
    <RestartModuleModal
      :visible="isShownRestartModuleModal"
      :node="status.node"
      @hide="isShownRestartModuleModal = false"
      @restarted="waitForServices"
    />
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
import RestartModuleModal from "@/components/RestartModuleModal.vue";
import ModuleTask from "@/mixins/moduleTask";
import { servicesToShow } from "@/servicesToShow";

// launcher can still be starting when the restart task ends
const STATUS_WAIT_MS = 30000;
const STATUS_RETRY_MS = 3000;

export default {
  name: "Status",
  components: { RestartModuleModal },
  mixins: [
    TaskService,
    QueryParamService,
    IconService,
    UtilService,
    PageTitleService,
    ModuleTask,
  ],

  pageTitle() {
    return this.$t("status.title") + " - " + this.appName;
  },
  data() {
    return {
      q: {
        page: "status",
      },
      urlCheckInterval: null,
      isRedirectChecked: false,
      redirectTimeout: 0,
      host: "",
      status: {
        instance: "",
        services: [],
        images: [],
      },
      imageColumns: ["name", "size", "created"],
      imageTablePage: [],
      isShownRestartModuleModal: false,
      isWaitingForServices: false,
      statusDeadline: 0,
      statusTimeout: 0,
      backupRepositories: [],
      backups: [],
      loading: {
        getStatus: false,
        listBackupRepositories: false,
        listBackups: false,
        getConfiguration: false,
      },
      error: {
        getStatus: "",
        listBackupRepositories: "",
        listBackups: "",
        getConfiguration: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "instanceLabel", "core", "appName"]),
    installationNodeTitle() {
      if (this.status && this.status.node) {
        if (this.status.node_ui_name) {
          return this.status.node_ui_name;
        } else {
          return this.$t("status.node") + " " + this.status.node;
        }
      } else {
        return "-";
      }
    },
    installationNodeTitleTooltip() {
      if (this.status && this.status.node_ui_name) {
        return this.$t("status.node") + " " + this.status.node;
      } else {
        return "";
      }
    },
    servicesList() {
      return servicesToShow(this.status.services, this.host);
    },
    i18nImageColumns() {
      return this.imageColumns.map((column) => this.$t("status." + column));
    },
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
  mounted() {
    this.redirectTimeout = setTimeout(
      () => (this.isRedirectChecked = true),
      200
    );
  },
  beforeDestroy() {
    clearTimeout(this.redirectTimeout);
    // A read still running must not plan another one
    this.statusDeadline = 0;
    clearTimeout(this.statusTimeout);
  },
  created() {
    this.getConfiguration();
    this.getStatus();
    this.listBackupRepositories();
  },
  methods: {
    goToNodeDetails() {
      this.core.$router.push(`/nodes/${this.status.node}`);
    },
    goToWebapp() {
      window.open(`https://${this.host}`, "_blank");
    },
    async getConfiguration() {
      this.loading.getConfiguration = true;
      this.error.getConfiguration = "";
      const showError = (message) => {
        this.error.getConfiguration = message;
        this.loading.getConfiguration = false;
      };
      await this.runModuleTask({
        action: "get-configuration",
        completed: (output) => {
          this.host = output.host;
          this.loading.getConfiguration = false;
        },
        aborted: showError,
        failed: showError,
      });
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
    waitForServices() {
      this.isWaitingForServices = true;
      this.error.getStatus = "";
      this.statusDeadline = Date.now() + STATUS_WAIT_MS;
      clearTimeout(this.statusTimeout);
      this.readServices();
    },
    // Only the services change, so the cards and the images do not flicker
    async readServices() {
      const retry = (message) => {
        if (Date.now() < this.statusDeadline) {
          clearTimeout(this.statusTimeout);
          this.statusTimeout = setTimeout(this.readServices, STATUS_RETRY_MS);
        } else {
          this.error.getStatus = message;
          this.isWaitingForServices = false;
        }
      };
      await this.runModuleTask({
        action: "get-status",
        completed: (output) => {
          this.status = { ...this.status, services: output.services };
          if (servicesToShow(output.services, this.host).length) {
            retry("");
          } else {
            this.isWaitingForServices = false;
          }
        },
        aborted: retry,
        failed: retry,
      });
    },
    async listBackupRepositories() {
      this.loading.listBackupRepositories = true;
      this.error.listBackupRepositories = "";
      const showError = (message) => {
        this.error.listBackupRepositories = message;
        this.loading.listBackupRepositories = false;
      };
      await this.runModuleTask({
        target: "cluster",
        action: "list-backup-repositories",
        completed: this.listBackupRepositoriesCompleted,
        aborted: showError,
        failed: showError,
      });
    },
    listBackupRepositoriesCompleted(output) {
      let backupRepositories = output.repositories.sort(
        this.sortByProperty("name")
      );
      this.backupRepositories = backupRepositories;
      this.loading.listBackupRepositories = false;
      this.listBackups();
    },
    async listBackups() {
      this.loading.listBackups = true;
      this.error.listBackups = "";
      const showError = (message) => {
        this.error.listBackups = message;
        this.loading.listBackups = false;
      };
      await this.runModuleTask({
        target: "cluster",
        action: "list-backups",
        completed: this.listBackupsCompleted,
        aborted: showError,
        failed: showError,
      });
    },
    listBackupsCompleted(output) {
      let backups = output.backups;
      backups.sort(this.sortByProperty("name"));

      // get repository name
      for (const backup of backups) {
        const repo = this.backupRepositories.find(
          (r) => r.id == backup.repository
        );

        if (repo) {
          backup.repoName = repo.name;
        }
      }
      this.backups = backups;
      this.loading.listBackups = false;
    },
  },
};
</script>

<style scoped lang="scss">
@import "../styles/carbon-utils";

.break-word {
  word-wrap: break-word;
  max-width: 30vw;
}
</style>
