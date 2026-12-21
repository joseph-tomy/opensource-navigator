package go_app

import (
	"errors"
	"go_app/models"
)

type UserService struct {
	Store models.Store
}

func NewUserService(store models.Store) *UserService {
	return &UserService{Store: store}
}

func (s *UserService) GetActiveEmail(id string) (string, error) {
	u, err := s.Store.FindByID(id)
	if err != nil {
		return "", err
	}
	if !u.IsActive() {
		return "", errors.New("inactive user")
	}
	return u.Email, nil
}
