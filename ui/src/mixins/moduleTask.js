//
// Copyright (C) 2026 Nethesis S.r.l.
// SPDX-License-Identifier: GPL-3.0-or-later
//

import to from "await-to-js";

// Runs a module, cluster or node action and reports how it ends.
// Needs the TaskService and UtilService mixins and the "core" and "instanceName" state.
export default {
  methods: {
    async runModuleTask({
      target = "module",
      nodeId,
      action,
      data,
      title,
      description,
      isNotificationHidden = true,
      completed,
      aborted,
      failed,
      validationFailed,
    }) {
      const eventId = this.getUuid();
      const root = this.core.$root;
      const handlers = {
        aborted: (taskResult, taskContext) => {
          console.error(`${taskContext.action} aborted`, taskResult);
          aborted(this.$t("error.generic_error"));
        },
        completed: (taskContext, taskResult) => completed(taskResult.output),
        "validation-failed": (errors) => {
          if (validationFailed) {
            validationFailed(errors);
          } else {
            console.error(`${action} validation failed`, errors);
          }
        },
      };
      // Only one event fires: drop all listeners, or they stay on the shell root
      // and keep this component alive after it is destroyed
      const listeners = Object.entries(handlers).map(([state, handler]) => [
        `${action}-${state}-${eventId}`,
        (...args) => {
          cleanup();
          handler(...args);
        },
      ]);
      const cleanup = () =>
        listeners.forEach(([event, listener]) => root.$off(event, listener));
      listeners.forEach(([event, listener]) => root.$on(event, listener));

      const extra = {
        title: title || this.$t("action." + action),
        isNotificationHidden,
        eventId,
      };
      if (description) {
        extra.description = description;
      }
      const task = { action, extra };
      if (data) {
        task.data = data;
      }
      const create = {
        module: () => this.createModuleTaskForApp(this.instanceName, task),
        cluster: () => this.createClusterTaskForApp(task),
        node: () => this.createNodeTaskForApp(nodeId, task),
      }[target];
      const [err] = await to(create());
      if (err) {
        cleanup();
        console.error(`error creating task ${action}`, err);
        failed(this.getErrorMessage(err));
      }
    },
  },
};
