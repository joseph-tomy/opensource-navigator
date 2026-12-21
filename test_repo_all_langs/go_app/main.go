package go_app

import (
	"fmt"
	"net/http"
	"go_app/handler"
	"go_app/models"
	"go_app/service"
)

func BootstrapServer() {
	h := handler.NewHandler(nil)
	s := service.NewUserService(nil)
	u := models.NewUser("1", "admin@example.com")
	fmt.Println(u.Email, s != nil)
	http.Handle("/", h)
}
