package go_app

import (
	"fmt"
	"net/http"
	"go_app/models"
)

type Handler struct {
	Store Store
}

func NewHandler(store Store) *Handler {
	return &Handler{Store: store}
}

func (h *Handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	user := NewUser("1", "dev@example.com")
	fmt.Fprintf(w, "user=%s active=%v model=%T", user.Email, user.IsActive(), models.User{})
}
