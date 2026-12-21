package go_app

import "time"

type User struct {
	ID        string
	Email     string
	CreatedAt time.Time
}

type Store interface {
	FindByID(id string) (*User, error)
}

func NewUser(id string, email string) *User {
	return &User{ID: id, Email: email, CreatedAt: time.Now()}
}

func (u *User) IsActive() bool {
	return u.Email != ""
}
