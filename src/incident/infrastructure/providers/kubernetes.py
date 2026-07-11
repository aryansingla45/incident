from datetime import datetime

from incident.infrastructure.providers.base import (
    K8sEvent,
    KubernetesProvider,
    KubernetesResult,
    PodInfo,
)


class KubernetesAPIProvider(KubernetesProvider):
    def __init__(self, kubeconfig: str | None = None) -> None:
        self._kubeconfig = kubeconfig

    async def investigate(
        self, namespace: str, service: str, start: datetime, end: datetime
    ) -> KubernetesResult:
        try:
            from kubernetes_asyncio import client, config

            if self._kubeconfig:
                await config.load_kube_config(config_file=self._kubeconfig)
            else:
                try:
                    config.load_incluster_config()
                except Exception:
                    await config.load_kube_config()

            v1 = client.CoreV1Api()
            pods_response = await v1.list_namespaced_pod(namespace=namespace, label_selector=f"app={service}")
            events_response = await v1.list_namespaced_event(namespace=namespace)

            pods = []
            issues = []
            for pod in pods_response.items:
                restarts = sum(
                    (c.restart_count or 0) for c in (pod.status.container_statuses or [])
                )
                status = pod.status.phase or "Unknown"
                pods.append(PodInfo(
                    name=pod.metadata.name,
                    namespace=namespace,
                    status=status,
                    restarts=restarts,
                    node=pod.spec.node_name,
                ))
                if restarts > 3:
                    issues.append(f"Pod {pod.metadata.name} has {restarts} restarts")
                for cs in pod.status.container_statuses or []:
                    if cs.state.waiting and cs.state.waiting.reason == "CrashLoopBackOff":
                        issues.append(f"CrashLoopBackOff: {pod.metadata.name}")
                    if cs.last_state and cs.last_state.terminated and cs.last_state.terminated.reason == "OOMKilled":
                        issues.append(f"OOMKilled: {pod.metadata.name}")

            events = []
            for event in events_response.items:
                if service in (event.involved_object.name or ""):
                    events.append(K8sEvent(
                        type=event.type or "Normal",
                        reason=event.reason or "",
                        message=event.message or "",
                        involved_object=event.involved_object.name or "",
                        timestamp=event.last_timestamp or datetime.now(),
                        count=event.count or 1,
                    ))

            return KubernetesResult(pods=pods, events=events, issues=issues)
        except Exception:
            return KubernetesResult(issues=["Kubernetes API not available"])
