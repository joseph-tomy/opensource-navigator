# require 'fake_commented_gem'
# class FakeCommentClass; end
# def fake_comment_method; end

module Outer
  class Inner
    def self.build(name)
      new(name)
    end

    def initialize(name)
      @name = name
    end

    def ready?
      !@name.nil?
    end
  end
end
