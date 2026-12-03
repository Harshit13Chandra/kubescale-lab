from fastapi import FastAPI, HTTPException
from kubernetes import client, config
from kubernetes.client.exceptions import ApiException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="KubeScale Dashboard API",
    description="Local API for monitoring the KubeScale Kubernetes cluster.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)


def load_kubernetes_config():
    """
    Load the kubeconfig from the local machine.

    This API runs on the Mac, not inside Kubernetes.
    """
    config.load_kube_config(context="kind-kubescale")


@app.on_event("startup")
def startup_event():
    load_kubernetes_config()


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "KubeScale Dashboard API",
    }


@app.get("/api/cluster")
def get_cluster():
    try:
        core_api = client.CoreV1Api()

        nodes = core_api.list_node()

        node_data = []

        for node in nodes.items:
            ready = False

            for condition in node.status.conditions or []:
                if condition.type == "Ready":
                    ready = condition.status == "True"

            node_data.append(
                {
                    "name": node.metadata.name,
                    "ready": ready,
                    "role": (
                        "control-plane"
                        if "node-role.kubernetes.io/control-plane"
                        in node.metadata.labels
                        else "worker"
                    ),
                    "kubernetes_version": (
                        node.status.node_info.kubelet_version
                    ),
                    "architecture": (
                        node.status.node_info.architecture
                    ),
                }
            )

        return {
            "cluster": "kubescale",
            "context": "kind-kubescale",
            "node_count": len(node_data),
            "nodes": node_data,
        }

    except ApiException as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Kubernetes API error: {exc.reason}",
        ) from exc


@app.get("/api/overview")
def get_overview():
    try:
        apps_api = client.AppsV1Api()
        autoscaling_api = client.AutoscalingV2Api()
        core_api = client.CoreV1Api()

        namespace = "kubescale"
        deployment = apps_api.read_namespaced_deployment(
            name="kubescale-app",
            namespace=namespace,
        )

        hpa_data = None

        try:
            hpa = autoscaling_api.read_namespaced_horizontal_pod_autoscaler(
                name="kubescale-app",
                namespace=namespace,
            )

            cpu_metric = next(
                (
                    metric for metric in (hpa.status.current_metrics or [])
                    if metric.type == "Resource"
                    and metric.resource
                    and metric.resource.name == "cpu"
                ),
                None,
            )

            current_cpu = None
            if cpu_metric and cpu_metric.resource.current.average_utilization is not None:
                current_cpu = cpu_metric.resource.current.average_utilization

            cpu_target = next(
                (
                    metric.resource.target.average_utilization
                    for metric in (hpa.spec.metrics or [])
                    if metric.type == "Resource"
                    and metric.resource
                    and metric.resource.name == "cpu"
                ),
                None,
            )

            hpa_data = {
                "name": hpa.metadata.name,
                "min_replicas": hpa.spec.min_replicas or 1,
                "max_replicas": hpa.spec.max_replicas,
                "current_replicas": hpa.status.current_replicas or 0,
                "desired_replicas": hpa.status.desired_replicas or 0,
                "current_cpu_utilization_percent": current_cpu,
                "target_cpu_utilization_percent": cpu_target,
            }

        except ApiException as exc:
            if exc.status != 404:
                raise

        return {
            "namespace": namespace,
            "deployment": deployment.metadata.name,
            "image": deployment.spec.template.spec.containers[0].image,
            "desired_replicas": deployment.spec.replicas,
            "ready_replicas": deployment.status.ready_replicas or 0,
            "available_replicas": deployment.status.available_replicas or 0,
            "updated_replicas": deployment.status.updated_replicas or 0,
            "hpa": hpa_data,
        }

    except ApiException as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Kubernetes API error: {exc.reason}",
        ) from exc


@app.get("/api/pods")
def get_pods():
    try:
        core_api = client.CoreV1Api()
        namespace = "kubescale"

        pods = core_api.list_namespaced_pod(namespace=namespace)
        pod_data = []

        for pod in pods.items:
            container_statuses = pod.status.container_statuses or []
            image = (
                pod.spec.containers[0].image
                if pod.spec.containers
                else None
            )

            ready = all(
                status.ready for status in container_statuses
            ) and len(container_statuses) > 0

            pod_data.append(
                {
                    "name": pod.metadata.name,
                    "phase": pod.status.phase,
                    "ready": ready,
                    "node": pod.spec.node_name,
                    "pod_ip": pod.status.pod_ip,
                    "image": image,
                    "restarts": sum(
                        status.restart_count
                        for status in container_statuses
                    ),
                    "created_at": (
                        pod.metadata.creation_timestamp.isoformat()
                        if pod.metadata.creation_timestamp
                        else None
                    ),
                }
            )

        return {
            "namespace": namespace,
            "count": len(pod_data),
            "pods": pod_data,
        }

    except ApiException as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Kubernetes API error: {exc.reason}",
        ) from exc
