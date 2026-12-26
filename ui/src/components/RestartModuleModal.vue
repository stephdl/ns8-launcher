<!--
  Copyright (C) 2026 Nethesis S.r.l.
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <NsModal
    size="default"
    kind="danger"
    :visible="visible"
    :isLoading="loading.restartModule"
    :primary-button-disabled="loading.restartModule"
    @modal-hidden="onModalHidden"
    @primary-click="restartModule"
  >
    <template slot="title">
      {{ core.$t("apps_status.restart_application") }}
    </template>
    <template slot="content">
      <p>
        {{ core.$t("software_center.restart_app", { name: appName }) }}
      </p>
      <NsInlineNotification
        v-if="error.restartModule"
        kind="error"
        :title="core.$t('action.restart-module')"
        :description="error.restartModule"
        :showCloseButton="false"
      />
    </template>
    <template slot="secondary-button">{{ core.$t("common.cancel") }}</template>
    <template slot="primary-button">{{
      core.$t("apps_status.restart_application")
    }}</template>
  </NsModal>
</template>

<script>
import { mapState } from "vuex";
import { UtilService, TaskService } from "@nethserver/ns8-ui-lib";
import ModuleTask from "@/mixins/moduleTask";

export default {
  name: "RestartModuleModal",
  mixins: [UtilService, TaskService, ModuleTask],
  props: {
    visible: {
      type: Boolean,
      required: true,
    },
    node: {
      // get-status returns it as a number
      type: [String, Number],
      default: "",
    },
  },
  data() {
    return {
      loading: { restartModule: false },
      error: { restartModule: "" },
    };
  },
  computed: {
    ...mapState(["instanceName", "instanceLabel", "core"]),
    appName() {
      return this.instanceLabel
        ? this.instanceLabel + " (" + this.instanceName + ")"
        : this.instanceName;
    },
  },
  methods: {
    async restartModule() {
      this.error.restartModule = "";
      this.loading.restartModule = true;
      const showError = (message) => {
        this.error.restartModule = message;
        this.loading.restartModule = false;
      };
      // A node action from the core, not one of ours
      await this.runModuleTask({
        target: "node",
        nodeId: this.node,
        action: "restart-module",
        data: { module_id: this.instanceName },
        title: this.core.$t("applications.restart_instance_name", {
          instance: this.instanceLabel || this.instanceName,
        }),
        description: this.core.$t("applications.restarting"),
        isNotificationHidden: false,
        completed: () => {
          this.loading.restartModule = false;
          this.$emit("restarted");
          this.$emit("hide");
        },
        aborted: showError,
        failed: showError,
      });
    },
    onModalHidden() {
      this.error.restartModule = "";
      this.$emit("hide");
    },
  },
};
</script>
