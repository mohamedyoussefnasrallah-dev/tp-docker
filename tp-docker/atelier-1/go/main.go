package main

import (
	"fmt"
	"runtime"
)

func main() {
	fmt.Println("Bonjour depuis Go, dans une image construite en deux étapes !")
	fmt.Printf("Compilé avec %s pour %s/%s\n", runtime.Version(), runtime.GOOS, runtime.GOARCH)
}
