#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken48"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken48

go 1.26.0
END
cat > "$d/cafe.go" <<'END'
// Package cafe turns a Cafe into tills and a sign outside the door.
package cafe

import (
	"context"
	"fmt"

	appsv1 "k8s.io/api/apps/v1"
	corev1 "k8s.io/api/core/v1"
	apierrors "k8s.io/apimachinery/pkg/api/errors"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	ctrl "sigs.k8s.io/controller-runtime"
	"sigs.k8s.io/controller-runtime/pkg/client"
)

type Reconciler struct {
	client.Client
}

func (r *Reconciler) Reconcile(ctx context.Context, req ctrl.Request) (ctrl.Result, error) {
	var cafe Cafe
	if err := r.Get(ctx, req.NamespacedName, &cafe); err != nil {
		return ctrl.Result{}, fmt.Errorf("read cafe: %w", err)
	}

	labels := map[string]string{"cafe": cafe.Name}
	tills := &appsv1.Deployment{
		ObjectMeta: metav1.ObjectMeta{Namespace: cafe.Namespace, Name: cafe.Name + "-till"},
		Spec: appsv1.DeploymentSpec{
			Replicas: &cafe.Spec.Tills,
			Selector: &metav1.LabelSelector{MatchLabels: labels},
			Template: corev1.PodTemplateSpec{
				ObjectMeta: metav1.ObjectMeta{Labels: labels},
				Spec:       corev1.PodSpec{Containers: []corev1.Container{{Name: "till", Image: "till:1"}}},
			},
		},
	}
	if err := r.Create(ctx, tills); err != nil && !apierrors.IsAlreadyExists(err) {
		return ctrl.Result{}, fmt.Errorf("tills of %s: %w", cafe.Name, err)
	}

	sign := &corev1.ConfigMap{
		ObjectMeta: metav1.ObjectMeta{Namespace: cafe.Namespace, GenerateName: cafe.Name + "-sign-"},
		Data:       map[string]string{"text": fmt.Sprintf("The Blue Cup, %d tills", cafe.Spec.Tills)},
	}
	if err := r.Create(ctx, sign); err != nil {
		return ctrl.Result{}, fmt.Errorf("sign of %s: %w", cafe.Name, err)
	}
	return ctrl.Result{}, nil
}
END
cat > "$d/cafe_test.go" <<'END'
package cafe

import (
	"testing"

	appsv1 "k8s.io/api/apps/v1"
	corev1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	clientgoscheme "k8s.io/client-go/kubernetes/scheme"
	ctrl "sigs.k8s.io/controller-runtime"
	"sigs.k8s.io/controller-runtime/pkg/client"
	"sigs.k8s.io/controller-runtime/pkg/client/fake"
)

var key = client.ObjectKey{Namespace: "default", Name: "airport"}

func setup(t *testing.T) (*Reconciler, func()) {
	t.Helper()
	scheme := runtime.NewScheme()
	clientgoscheme.AddToScheme(scheme)
	AddToScheme(scheme)
	cafe := &Cafe{ObjectMeta: metav1.ObjectMeta{Namespace: key.Namespace, Name: key.Name, UID: "42"}, Spec: Spec{Tills: 2}}
	r := &Reconciler{fake.NewClientBuilder().WithScheme(scheme).WithObjects(cafe).Build()}
	return r, func() {
		t.Helper()
		if _, err := r.Reconcile(t.Context(), ctrl.Request{NamespacedName: key}); err != nil {
			t.Fatal(err)
		}
	}
}

func tills(t *testing.T, r *Reconciler) *appsv1.Deployment {
	t.Helper()
	var list appsv1.DeploymentList
	if err := r.List(t.Context(), &list); err != nil || len(list.Items) != 1 {
		t.Fatalf("%d deployments, want 1 (%v)", len(list.Items), err)
	}
	return &list.Items[0]
}

func TestNewNumber(t *testing.T) {
	r, reconcile := setup(t)
	reconcile()
	var cafe Cafe
	if err := r.Get(t.Context(), key, &cafe); err != nil {
		t.Fatal(err)
	}
	cafe.Spec.Tills = 4
	if err := r.Update(t.Context(), &cafe); err != nil {
		t.Fatal(err)
	}
	reconcile()
	if n := *tills(t, r).Spec.Replicas; n != 4 {
		t.Errorf("%d tills after the change, want 4", n)
	}
}

func TestOwner(t *testing.T) {
	r, reconcile := setup(t)
	reconcile()
	owner := metav1.GetControllerOf(tills(t, r))
	if owner == nil || owner.Name != "airport" {
		t.Errorf("the tills belong to %v, want the cafe airport", owner)
	}
}

func TestDeleted(t *testing.T) {
	r, _ := setup(t)
	gone := ctrl.Request{NamespacedName: client.ObjectKey{Namespace: "default", Name: "gone"}}
	if _, err := r.Reconcile(t.Context(), gone); err != nil {
		t.Errorf("a deleted cafe is reported as an error, so it is tried forever: %v", err)
	}
}

func TestOneSign(t *testing.T) {
	r, reconcile := setup(t)
	for range 5 {
		reconcile()
	}
	var signs corev1.ConfigMapList
	if err := r.List(t.Context(), &signs); err != nil || len(signs.Items) != 1 {
		t.Errorf("%d signs after 5 rounds, want 1 (%v)", len(signs.Items), err)
	}
}
END
cat > "$d/go.mod" <<'END'
module example.com/broken48

go 1.26.0

require (
	k8s.io/api v0.37.0
	k8s.io/apimachinery v0.37.0
	k8s.io/client-go v0.37.0
	sigs.k8s.io/controller-runtime v0.25.3
)
END
cat > "$d/types.go" <<'END'
package cafe

import (
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/apimachinery/pkg/runtime/schema"
)

// The word "Cafe". There is no fault in this file.

type Spec struct {
	Tills int32 `json:"tills"`
}

type Cafe struct {
	metav1.TypeMeta   `json:",inline"`
	metav1.ObjectMeta `json:"metadata,omitempty"`
	Spec              Spec `json:"spec"`
}

func (c *Cafe) DeepCopyObject() runtime.Object {
	out := *c
	out.ObjectMeta = *c.ObjectMeta.DeepCopy()
	return &out
}

func AddToScheme(s *runtime.Scheme) error {
	gv := schema.GroupVersion{Group: "shop.example.com", Version: "v1"}
	s.AddKnownTypes(gv, &Cafe{})
	metav1.AddToGroupVersion(s, gv)
	return nil
}
END
echo "Broken. Go to $d and run: go mod tidy && go test ."
