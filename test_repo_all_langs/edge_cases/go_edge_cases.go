package edge_cases

// import "fake/comment/pkg"
// type FakeCommentStruct struct {}
// func FakeCommentFunc() {}

import (
	"strings"
)

type RealStruct struct {
	Name string
}

func RealGoFunc(s string) string {
	return strings.TrimSpace(s)
}
