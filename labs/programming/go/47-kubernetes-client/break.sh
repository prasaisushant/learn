#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
d="$HOME/code/broken47"
rm -rf "$d"
mkdir -p "$d"
cat > "$d/go.mod" <<'END'
module example.com/broken47

go 1.26.0
END
cat > "$d/go.mod" <<'END'
module example.com/broken47

go 1.26.0

require (
	k8s.io/api v0.38.0
	k8s.io/apimachinery v0.38.0
	k8s.io/client-go v0.38.0
)
END
cat > "$d/mark.go" <<'END'
// Package mark puts labels on the shops (deployments) of a cluster.
package mark

import (
	"context"

	appsv1 "k8s.io/api/apps/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/client-go/kubernetes"
)

const Label = "cafe.example.com/checked"

// Mark puts the label on a deployment in the cluster.
func Mark(ctx context.Context, client kubernetes.Interface, namespace, name string) error {
	deployments := client.AppsV1().Deployments(namespace)
	d, err := deployments.Get(ctx, name, metav1.GetOptions{})
	if err != nil {
		return err
	}
	if d.Labels == nil {
		d.Labels = map[string]string{}
	}
	d.Labels[Label] = "yes"
	_, err = deployments.Update(ctx, d, metav1.UpdateOptions{})
	return err
}

// Labelled returns how a deployment from the cache would look with the label.
func Labelled(d *appsv1.Deployment) *appsv1.Deployment {
	if d.Labels == nil {
		d.Labels = map[string]string{}
	}
	d.Labels[Label] = "yes"
	return d
}

// NameOf returns the name from an event of an informer, for deletions as well.
func NameOf(obj any) string {
	d := obj.(*appsv1.Deployment)
	return d.Namespace + "/" + d.Name
}
END
cat > "$d/mark_test.go" <<'END'
package mark

import (
	"errors"
	"testing"

	appsv1 "k8s.io/api/apps/v1"
	apierrors "k8s.io/apimachinery/pkg/api/errors"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/apimachinery/pkg/runtime/schema"
	"k8s.io/client-go/kubernetes/fake"
	ktesting "k8s.io/client-go/testing"
	"k8s.io/client-go/tools/cache"
)

func shop() *appsv1.Deployment {
	return &appsv1.Deployment{ObjectMeta: metav1.ObjectMeta{Namespace: "harbour", Name: "web"}}
}

func TestMarkWhenOthersAreFaster(t *testing.T) {
	client := fake.NewClientset(shop())
	gets, updates := 0, 0
	client.PrependReactor("get", "deployments", func(ktesting.Action) (bool, runtime.Object, error) {
		gets++
		return false, nil, nil
	})
	client.PrependReactor("update", "deployments", func(ktesting.Action) (bool, runtime.Object, error) {
		updates++
		if updates <= 2 { // twice, somebody else was faster
			return true, nil, apierrors.NewConflict(schema.GroupResource{Resource: "deployments"}, "web", errors.New("too late"))
		}
		return false, nil, nil
	})
	if err := Mark(t.Context(), client, "harbour", "web"); err != nil {
		t.Fatal(err)
	}
	if gets != updates {
		t.Errorf("read %d times, written %d times: read again before each attempt", gets, updates)
	}
	d, err := client.AppsV1().Deployments("harbour").Get(t.Context(), "web", metav1.GetOptions{})
	if err != nil || d.Labels[Label] != "yes" {
		t.Errorf("no label: %v, %v", d.Labels, err)
	}
}

func TestCacheStaysClean(t *testing.T) {
	cached := shop()
	if d := Labelled(cached); d.Labels[Label] != "yes" {
		t.Error("the copy has no label")
	}
	if len(cached.Labels) != 0 {
		t.Errorf("the object in the cache was changed: %v", cached.Labels)
	}
}

func TestNameOf(t *testing.T) {
	if got := NameOf(shop()); got != "harbour/web" {
		t.Errorf("got %q", got)
	}
	missed := cache.DeletedFinalStateUnknown{Key: "harbour/web", Obj: shop()}
	if got := NameOf(missed); got != "harbour/web" {
		t.Errorf("missed deletion: got %q", got)
	}
}
END
echo "Broken. Go to $d and run: go mod tidy && go test"
