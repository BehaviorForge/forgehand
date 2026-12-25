"""Small synthetic project with a framework and a test target."""

PROJECT = r'''// !$*UTF8*$!
{
 rootObject = P;
 objects = {
  P /* Project */ = {isa = PBXProject; targets = (A, B, T,); };
  A = {isa = PBXNativeTarget; name = "Demo App";
       productType = "com.apple.product-type.application";
       buildConfigurationList = L; dependencies = (D,);
       shellScript = "echo \"private; }\""; };
  D = {isa = PBXTargetDependency; target = B /* Core */; };
  B = {isa = PBXNativeTarget; name = Core; productType = com.apple.product-type.framework; };
  T = {isa = PBXNativeTarget; name = DemoTests;
       productType = "com.apple.product-type.bundle.unit-test"; };
  L = {isa = XCConfigurationList; buildConfigurations = (C); };
  C = {isa = XCBuildConfiguration; name = Debug; buildSettings = {
       IPHONEOS_DEPLOYMENT_TARGET = 17.0; SWIFT_VERSION = 5.0;
       DEVELOPMENT_TEAM = private; OTHER_FLAGS = ("$(inherited)", "-DPRIVATE",); }; };
 };
}
'''
